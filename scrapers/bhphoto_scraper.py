import re
import json
from typing import List, Dict
from bs4 import BeautifulSoup
from .base_scraper import BaseScraper


class BHPhotoScraper(BaseScraper):
    """Scraper for B&H Photo"""

    BASE_URL = "https://www.bhphotovideo.com/c/search"

    @property
    def site_name(self) -> str:
        return "B&H Photo"

    def _build_search_query(self, model: str, chip: str, screen_size: str,
                            ram: str, storage: str) -> str:
        query_parts = ["Apple", "MacBook"]

        if model.lower() == "air":
            query_parts.append("Air")
        elif model.lower() == "pro":
            query_parts.append("Pro")

        chip_map = {'m5': 'M5', 'm5_pro': 'M5 Pro', 'm5_max': 'M5 Max'}
        if chip in chip_map:
            query_parts.append(chip_map[chip])

        return " ".join(query_parts)

    def search_macbook(self, model: str, chip: str, screen_size: str,
                       ram: str, storage: str, color: str) -> List[Dict]:
        results = []
        query = self._build_search_query(model, chip, screen_size, ram, storage)

        url = f"{self.BASE_URL}?q={query.replace(' ', '%20')}&sts=ma"
        response = self._safe_request(url)

        if not response:
            return results

        soup = BeautifulSoup(response.text, 'html.parser')

        # Find product items
        products = soup.select('[data-selenium="miniProductPage"], .product-item, [itemtype="http://schema.org/Product"]')

        for product in products:
            try:
                # Get title
                title_elem = product.select_one('[data-selenium="miniProductPageProductName"], .product-name a, h3 a')
                if not title_elem:
                    continue

                name = title_elem.get_text(strip=True)

                # Skip non-MacBooks
                if 'macbook' not in name.lower():
                    continue

                # Check chip match
                if not self._matches_chip(name, chip):
                    continue

                # Get price
                price = 0
                price_elem = product.select_one('[data-selenium="uppedDecimalPriceFirst"], .price, [itemprop="price"]')
                if price_elem:
                    price_content = price_elem.get('content') or price_elem.get_text()
                    price = self._extract_price(str(price_content))

                # Get URL
                link = title_elem.get('href', '')
                if link and not link.startswith('http'):
                    link = f"https://www.bhphotovideo.com{link}"

                # Check stock
                in_stock = True
                stock_elem = product.select_one('[data-selenium="stockStatus"], .availability')
                if stock_elem:
                    stock_text = stock_elem.get_text().lower()
                    if 'out of stock' in stock_text or 'back-order' in stock_text:
                        in_stock = False

                if price > 0:
                    results.append({
                        'name': name,
                        'price': price,
                        'url': link,
                        'site': self.site_name,
                        'in_stock': in_stock,
                        'specs': self._extract_specs(name)
                    })

            except Exception:
                continue

        # Try JSON-LD
        results.extend(self._parse_json_ld(soup, chip))

        return results

    def _parse_json_ld(self, soup: BeautifulSoup, chip: str) -> List[Dict]:
        """Parse JSON-LD structured data"""
        results = []
        scripts = soup.find_all('script', type='application/ld+json')

        for script in scripts:
            try:
                data = json.loads(script.string)
                items = data if isinstance(data, list) else [data]

                for item in items:
                    if item.get('@type') != 'Product':
                        continue

                    name = item.get('name', '').lower()
                    if 'macbook' not in name:
                        continue

                    if not self._matches_chip(name, chip):
                        continue

                    offers = item.get('offers', {})
                    if isinstance(offers, list):
                        offers = offers[0] if offers else {}

                    price = offers.get('price', 0)
                    if isinstance(price, str):
                        price = self._extract_price(price)

                    results.append({
                        'name': item.get('name', ''),
                        'price': float(price) if price else 0,
                        'url': item.get('url', ''),
                        'site': self.site_name,
                        'in_stock': offers.get('availability', '').lower() != 'outofstock',
                        'specs': self._extract_specs(item.get('name', ''))
                    })

            except (json.JSONDecodeError, TypeError):
                continue

        return results

    def _matches_chip(self, name: str, chip: str) -> bool:
        """Check if product matches desired chip"""
        name_lower = name.lower()
        chip_patterns = {
            'm5': ['m5'],
            'm5_pro': ['m5 pro'],
            'm5_max': ['m5 max']
        }
        if chip in chip_patterns:
            if chip == 'm5':
                return 'm5' in name_lower and 'm5 pro' not in name_lower and 'm5 max' not in name_lower
            return any(p in name_lower for p in chip_patterns[chip])
        return True

    def _extract_price(self, price_text: str) -> float:
        """Extract numeric price from text"""
        match = re.search(r'[\$]?([\d,]+(?:\.\d{2})?)', str(price_text).replace(',', ''))
        if match:
            return float(match.group(1).replace(',', ''))
        return 0

    def _extract_specs(self, name: str) -> Dict:
        """Extract specs from product name"""
        specs = {}
        name_lower = name.lower()

        if 'm5 max' in name_lower:
            specs['chip'] = 'M5 Max'
        elif 'm5 pro' in name_lower:
            specs['chip'] = 'M5 Pro'
        elif 'm5' in name_lower:
            specs['chip'] = 'M5'

        size_match = re.search(r'(\d{2})[\-\s]?"?\s*(inch)?', name_lower)
        if size_match:
            specs['screen_size'] = size_match.group(1)

        ram_match = re.search(r'(\d+)\s*gb\s*(memory|ram|unified)', name_lower)
        if ram_match:
            specs['ram'] = ram_match.group(1)

        storage_match = re.search(r'(\d+)\s*(gb|tb)\s*(ssd)?', name_lower)
        if storage_match:
            amount = int(storage_match.group(1))
            if storage_match.group(2).lower() == 'tb':
                amount *= 1024
            if amount >= 256:
                specs['storage'] = str(amount)

        return specs
