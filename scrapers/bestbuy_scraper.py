import re
import json
from typing import List, Dict
from bs4 import BeautifulSoup
from .base_scraper import BaseScraper


class BestBuyScraper(BaseScraper):
    """Scraper for Best Buy"""

    BASE_URL = "https://www.bestbuy.com/site/searchpage.jsp"

    @property
    def site_name(self) -> str:
        return "Best Buy"

    def _build_search_query(self, model: str, chip: str, screen_size: str,
                            ram: str, storage: str) -> str:
        query_parts = ["MacBook"]

        if model.lower() == "air":
            query_parts.append("Air")
        elif model.lower() == "pro":
            query_parts.append("Pro")

        chip_map = {'m5': 'M5', 'm5_pro': 'M5 Pro', 'm5_max': 'M5 Max'}
        if chip in chip_map:
            query_parts.append(chip_map[chip])

        if screen_size:
            query_parts.append(f'{screen_size}"')

        return " ".join(query_parts)

    def search_macbook(self, model: str, chip: str, screen_size: str,
                       ram: str, storage: str, color: str) -> List[Dict]:
        results = []
        query = self._build_search_query(model, chip, screen_size, ram, storage)

        params = {
            'st': query,
            'qp': 'category_facet=pcmcat247400050000',  # Laptops category
        }

        url = f"{self.BASE_URL}?st={query.replace(' ', '+')}"
        response = self._safe_request(url)

        if not response:
            return results

        soup = BeautifulSoup(response.text, 'html.parser')

        # Try to find product listings
        product_items = soup.select('.sku-item, [data-sku-id], .list-item')

        for item in product_items:
            try:
                name_elem = item.select_one('.sku-title a, .sku-header a, h4.sku-header a')
                price_elem = item.select_one('[data-price], .priceView-customer-price span, .pricing-price__regular-price')

                if not name_elem:
                    continue

                name = name_elem.get_text(strip=True)

                # Skip if not a MacBook
                if 'macbook' not in name.lower():
                    continue

                # Skip if doesn't match our chip
                if not self._matches_chip(name, chip):
                    continue

                price = 0
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    price = self._extract_price(price_text)

                link = name_elem.get('href', '')
                if link and not link.startswith('http'):
                    link = f"https://www.bestbuy.com{link}"

                # Check stock status
                stock_elem = item.select_one('.fulfillment-add-to-cart-button button, .add-to-cart-button')
                in_stock = True
                if stock_elem:
                    button_text = stock_elem.get_text(strip=True).lower()
                    in_stock = 'sold out' not in button_text and 'unavailable' not in button_text

                if price > 0:
                    results.append({
                        'name': name,
                        'price': price,
                        'url': link,
                        'site': self.site_name,
                        'in_stock': in_stock,
                        'specs': self._extract_specs(name)
                    })

            except Exception as e:
                continue

        # Also try JSON-LD data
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
                    if item.get('@type') not in ['Product', 'ItemList']:
                        continue

                    if item.get('@type') == 'ItemList':
                        for list_item in item.get('itemListElement', []):
                            product = list_item.get('item', {})
                            if self._is_valid_macbook(product, chip):
                                results.append(self._format_product(product))
                    elif self._is_valid_macbook(item, chip):
                        results.append(self._format_product(item))

            except (json.JSONDecodeError, TypeError):
                continue

        return results

    def _is_valid_macbook(self, product: dict, chip: str) -> bool:
        """Check if product is a valid MacBook matching our criteria"""
        name = product.get('name', '').lower()
        if 'macbook' not in name:
            return False
        return self._matches_chip(name, chip)

    def _matches_chip(self, name: str, chip: str) -> bool:
        """Check if product matches desired chip"""
        name_lower = name.lower()
        chip_patterns = {
            'm5': ['m5', 'apple m5'],
            'm5_pro': ['m5 pro'],
            'm5_max': ['m5 max']
        }
        if chip in chip_patterns:
            return any(p in name_lower for p in chip_patterns[chip])
        return True

    def _format_product(self, product: dict) -> Dict:
        """Format product data"""
        offers = product.get('offers', {})
        if isinstance(offers, list):
            offers = offers[0] if offers else {}

        price = offers.get('price', 0)
        if isinstance(price, str):
            price = self._extract_price(price)

        return {
            'name': product.get('name', ''),
            'price': float(price) if price else 0,
            'url': product.get('url', ''),
            'site': self.site_name,
            'in_stock': offers.get('availability', '').lower() != 'outofstock',
            'specs': self._extract_specs(product.get('name', ''))
        }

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

        storage_match = re.search(r'(\d+)\s*(gb|tb)\s*(ssd|storage)', name_lower)
        if storage_match:
            amount = int(storage_match.group(1))
            if storage_match.group(2).lower() == 'tb':
                amount *= 1024
            specs['storage'] = str(amount)

        return specs
