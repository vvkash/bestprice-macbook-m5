import re
import json
from typing import List, Dict
from bs4 import BeautifulSoup
from .base_scraper import BaseScraper


class AmazonScraper(BaseScraper):
    """Scraper for Amazon"""

    BASE_URL = "https://www.amazon.com/s"

    @property
    def site_name(self) -> str:
        return "Amazon"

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

        if screen_size:
            query_parts.append(f'{screen_size} inch')

        if ram:
            query_parts.append(f'{ram}GB')

        return " ".join(query_parts)

    def search_macbook(self, model: str, chip: str, screen_size: str,
                       ram: str, storage: str, color: str) -> List[Dict]:
        results = []
        query = self._build_search_query(model, chip, screen_size, ram, storage)

        url = f"{self.BASE_URL}?k={query.replace(' ', '+')}&i=electronics"
        response = self._safe_request(url)

        if not response:
            return results

        soup = BeautifulSoup(response.text, 'html.parser')

        # Find product cards
        product_cards = soup.select('[data-component-type="s-search-result"], .s-result-item[data-asin]')

        for card in product_cards:
            try:
                asin = card.get('data-asin', '')
                if not asin:
                    continue

                # Get product title
                title_elem = card.select_one('h2 a span, .a-text-normal')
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
                price_whole = card.select_one('.a-price-whole')
                price_fraction = card.select_one('.a-price-fraction')

                if price_whole:
                    price_text = price_whole.get_text(strip=True).replace(',', '').replace('.', '')
                    fraction = price_fraction.get_text(strip=True) if price_fraction else '00'
                    try:
                        price = float(f"{price_text}.{fraction}")
                    except ValueError:
                        continue

                # Get URL
                link_elem = card.select_one('h2 a, a.a-link-normal[href*="/dp/"]')
                url = ""
                if link_elem and link_elem.get('href'):
                    href = link_elem['href']
                    if href.startswith('/'):
                        url = f"https://www.amazon.com{href}"
                    else:
                        url = href

                # Check stock
                in_stock = True
                stock_elem = card.select_one('.a-color-price')
                if stock_elem and 'currently unavailable' in stock_elem.get_text().lower():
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
            'm5': ['m5', 'apple m5'],
            'm5_pro': ['m5 pro'],
            'm5_max': ['m5 max']
        }
        if chip in chip_patterns:
            # Check for the chip pattern, but exclude more specific variants
            if chip == 'm5':
                return 'm5' in name_lower and 'm5 pro' not in name_lower and 'm5 max' not in name_lower
            return any(p in name_lower for p in chip_patterns[chip])
        return True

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

        size_match = re.search(r'(\d{2})[\-\s]?(inch|")', name_lower)
        if size_match:
            specs['screen_size'] = size_match.group(1)

        ram_match = re.search(r'(\d+)\s*gb\s*(unified\s*)?(memory|ram)?', name_lower)
        if ram_match:
            specs['ram'] = ram_match.group(1)

        storage_match = re.search(r'(\d+)\s*(gb|tb)\s*(ssd)?', name_lower)
        if storage_match:
            amount = int(storage_match.group(1))
            unit = storage_match.group(2).lower()
            if unit == 'tb':
                amount *= 1024
            # Only count as storage if it's a reasonable size
            if amount >= 256:
                specs['storage'] = str(amount)

        return specs
