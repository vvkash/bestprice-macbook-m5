import re
import json
from typing import List, Dict
from bs4 import BeautifulSoup
from .base_scraper import BaseScraper


class CostcoScraper(BaseScraper):
    """Scraper for Costco"""

    BASE_URL = "https://www.costco.com/CatalogSearch"

    @property
    def site_name(self) -> str:
        return "Costco"

    def __init__(self):
        super().__init__()
        # Costco needs additional headers
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        })

    def _build_search_query(self, model: str, chip: str, screen_size: str) -> str:
        query_parts = ["MacBook"]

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
        query = self._build_search_query(model, chip, screen_size)

        url = f"{self.BASE_URL}?dept=All&keyword={query.replace(' ', '+')}"
        response = self._safe_request(url)

        if not response:
            return results

        soup = BeautifulSoup(response.text, 'html.parser')

        # Find product listings
        products = soup.select('.product-tile, .product, [data-product-id]')

        for product in products:
            try:
                # Get title
                title_elem = product.select_one('.description a, .product-title a, a[automation-id="productDescriptionLink"]')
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
                price_elem = product.select_one('.price, [automation-id="productPriceOutput"]')
                if price_elem:
                    price = self._extract_price(price_elem.get_text())

                # Get URL
                url = title_elem.get('href', '')
                if url and not url.startswith('http'):
                    url = f"https://www.costco.com{url}"

                # Check stock
                in_stock = True
                oos_elem = product.select_one('.out-of-stock, .oos-overlay')
                if oos_elem:
                    in_stock = False

                if price > 0:
                    results.append({
                        'name': name,
                        'price': price,
                        'url': url,
                        'site': self.site_name,
                        'in_stock': in_stock,
                        'specs': self._extract_specs(name)
                    })

            except Exception:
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

        storage_match = re.search(r'(\d+)\s*(gb|tb)\s*(ssd|storage)?', name_lower)
        if storage_match:
            amount = int(storage_match.group(1))
            if storage_match.group(2).lower() == 'tb':
                amount *= 1024
            if amount >= 256:
                specs['storage'] = str(amount)

        return specs
