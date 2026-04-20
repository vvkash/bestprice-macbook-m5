import re
import json
from typing import List, Dict
from bs4 import BeautifulSoup
from .base_scraper import BaseScraper


class AppleScraper(BaseScraper):
    """Scraper for Apple Store"""

    BASE_URL = "https://www.apple.com/shop/buy-mac"
    EDUCATION_URL = "https://www.apple.com/us-edu/shop/buy-mac"

    @property
    def site_name(self) -> str:
        return "Apple Store"

    def _build_search_url(self, model: str, is_education: bool = False) -> str:
        base = self.EDUCATION_URL if is_education else self.BASE_URL
        if model.lower() == "air":
            return f"{base}/macbook-air"
        elif model.lower() == "pro":
            return f"{base}/macbook-pro"
        return base

    def search_macbook(self, model: str, chip: str, screen_size: str,
                       ram: str, storage: str, color: str) -> List[Dict]:
        results = []

        # Search regular Apple Store
        results.extend(self._scrape_apple(model, chip, screen_size, ram, storage, color, False))

        return results

    def search_education(self, model: str, chip: str, screen_size: str,
                         ram: str, storage: str, color: str) -> List[Dict]:
        """Search Apple Education Store for student pricing"""
        return self._scrape_apple(model, chip, screen_size, ram, storage, color, True)

    def _scrape_apple(self, model: str, chip: str, screen_size: str,
                      ram: str, storage: str, color: str, is_education: bool) -> List[Dict]:
        results = []
        url = self._build_search_url(model, is_education)
        response = self._safe_request(url)

        if not response:
            return results

        soup = BeautifulSoup(response.text, 'html.parser')

        # Apple uses JSON-LD for product data
        scripts = soup.find_all('script', type='application/ld+json')
        for script in scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, dict) and data.get('@type') == 'Product':
                    results.append(self._parse_product(data, is_education, url))
                elif isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and item.get('@type') == 'Product':
                            results.append(self._parse_product(item, is_education, url))
            except (json.JSONDecodeError, TypeError):
                continue

        # Also try parsing product tiles
        product_tiles = soup.select('.rf-hcard, .as-producttile, [data-autom="productTile"]')
        for tile in product_tiles:
            try:
                name_elem = tile.select_one('.rf-hcard-content-title, .as-productname, h3')
                price_elem = tile.select_one('.rf-hcard-price, .as-price-currentprice, [data-autom="productPrice"]')
                link_elem = tile.select_one('a[href]')

                if name_elem and price_elem:
                    name = name_elem.get_text(strip=True)
                    price_text = price_elem.get_text(strip=True)
                    price = self._extract_price(price_text)

                    if price and self._matches_specs(name, chip, screen_size, ram, storage):
                        results.append({
                            'name': name,
                            'price': price,
                            'url': f"https://www.apple.com{link_elem['href']}" if link_elem else url,
                            'site': "Apple Education" if is_education else "Apple Store",
                            'in_stock': True,
                            'specs': self._extract_specs(name)
                        })
            except Exception:
                continue

        return results

    def _parse_product(self, data: dict, is_education: bool, url: str) -> Dict:
        offers = data.get('offers', {})
        if isinstance(offers, list):
            offers = offers[0] if offers else {}

        price = offers.get('price', 0)
        if isinstance(price, str):
            price = self._extract_price(price)

        return {
            'name': data.get('name', 'MacBook'),
            'price': float(price) if price else 0,
            'url': data.get('url', url),
            'site': "Apple Education" if is_education else "Apple Store",
            'in_stock': offers.get('availability', '').lower() != 'outofstock',
            'specs': self._extract_specs(data.get('name', ''))
        }

    def _extract_price(self, price_text: str) -> float:
        """Extract numeric price from text"""
        match = re.search(r'[\$]?([\d,]+(?:\.\d{2})?)', price_text.replace(',', ''))
        if match:
            return float(match.group(1).replace(',', ''))
        return 0

    def _matches_specs(self, name: str, chip: str, screen_size: str,
                       ram: str, storage: str) -> bool:
        """Check if product name matches desired specs"""
        name_lower = name.lower()

        # Check chip
        chip_patterns = {
            'm5': ['m5', 'apple m5'],
            'm5_pro': ['m5 pro'],
            'm5_max': ['m5 max']
        }
        if chip in chip_patterns:
            if not any(p in name_lower for p in chip_patterns[chip]):
                return False

        # Check screen size
        if screen_size and f'{screen_size}"' not in name and f'{screen_size}-inch' not in name_lower:
            return False

        return True

    def _extract_specs(self, name: str) -> Dict:
        """Extract specs from product name"""
        specs = {}
        name_lower = name.lower()

        # Extract chip
        if 'm5 max' in name_lower:
            specs['chip'] = 'M5 Max'
        elif 'm5 pro' in name_lower:
            specs['chip'] = 'M5 Pro'
        elif 'm5' in name_lower:
            specs['chip'] = 'M5'

        # Extract screen size
        size_match = re.search(r'(\d{2})[\-\s]?inch', name_lower)
        if size_match:
            specs['screen_size'] = size_match.group(1)

        # Extract RAM
        ram_match = re.search(r'(\d+)\s*gb\s*(unified\s*)?memory', name_lower)
        if ram_match:
            specs['ram'] = ram_match.group(1)

        # Extract storage
        storage_match = re.search(r'(\d+)\s*(gb|tb)\s*ssd', name_lower)
        if storage_match:
            amount = int(storage_match.group(1))
            if storage_match.group(2).lower() == 'tb':
                amount *= 1024
            specs['storage'] = str(amount)

        return specs
