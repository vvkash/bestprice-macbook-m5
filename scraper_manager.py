import json
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path

from scrapers.apple_scraper import AppleScraper
from scrapers.bestbuy_scraper import BestBuyScraper
from scrapers.amazon_scraper import AmazonScraper
from scrapers.costco_scraper import CostcoScraper
from scrapers.bhphoto_scraper import BHPhotoScraper


class ScraperManager:
    """Manages all scrapers and aggregates results"""

    def __init__(self, config_path: str = "config.json"):
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.scrapers = {
            'apple': AppleScraper(),
            'apple_education': AppleScraper(),
            'bestbuy': BestBuyScraper(),
            'amazon': AmazonScraper(),
            'costco': CostcoScraper(),
            'bhphoto': BHPhotoScraper(),
        }

    def _load_config(self) -> dict:
        """Load configuration from file"""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                return json.load(f)
        return {}

    def save_config(self):
        """Save configuration to file"""
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=2)

    def get_preferences(self) -> dict:
        """Get current MacBook preferences"""
        return self.config.get('macbook_preferences', {})

    def set_preferences(self, model: str, chip: str, screen_size: str,
                        ram: str, storage: str, color: str):
        """Set MacBook preferences"""
        self.config['macbook_preferences'] = {
            'model': model,
            'chip': chip,
            'screen_size': screen_size,
            'ram': ram,
            'storage': storage,
            'color': color
        }
        self.save_config()

    def scrape_all(self) -> List[Dict]:
        """Scrape all configured sites and return results"""
        prefs = self.get_preferences()
        all_results = []
        sites_to_scrape = self.config.get('sites_to_scrape', list(self.scrapers.keys()))

        print(f"\n{'='*60}")
        print(f"  MacBook Price Scraper - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}")
        print(f"\nSearching for: MacBook {prefs.get('model', 'Pro').title()}")
        print(f"  Chip: {prefs.get('chip', 'M5').upper().replace('_', ' ')}")
        print(f"  Screen: {prefs.get('screen_size', '14')}\"")
        print(f"  RAM: {prefs.get('ram', '16')}GB")
        print(f"  Storage: {prefs.get('storage', '512')}GB")
        print(f"\n{'-'*60}\n")

        for site_name in sites_to_scrape:
            if site_name not in self.scrapers:
                continue

            scraper = self.scrapers[site_name]
            print(f"Scraping {scraper.site_name}...", end=" ", flush=True)

            try:
                if site_name == 'apple_education':
                    results = scraper.search_education(
                        model=prefs.get('model', 'pro'),
                        chip=prefs.get('chip', 'm5'),
                        screen_size=prefs.get('screen_size', '14'),
                        ram=prefs.get('ram', '16'),
                        storage=prefs.get('storage', '512'),
                        color=prefs.get('color', 'any')
                    )
                else:
                    results = scraper.search_macbook(
                        model=prefs.get('model', 'pro'),
                        chip=prefs.get('chip', 'm5'),
                        screen_size=prefs.get('screen_size', '14'),
                        ram=prefs.get('ram', '16'),
                        storage=prefs.get('storage', '512'),
                        color=prefs.get('color', 'any')
                    )

                all_results.extend(results)
                print(f"Found {len(results)} result(s)")

            except Exception as e:
                print(f"Error: {e}")

        # Sort by price
        all_results.sort(key=lambda x: x.get('price', float('inf')))

        # Update price history
        self._update_price_history(all_results)

        return all_results

    def _update_price_history(self, results: List[Dict]):
        """Update price history with new results"""
        if not results:
            return

        history_entry = {
            'timestamp': datetime.now().isoformat(),
            'lowest_price': min(r['price'] for r in results if r['price'] > 0) if results else 0,
            'results_count': len(results),
            'prices': {r['site']: r['price'] for r in results if r['price'] > 0}
        }

        if 'price_history' not in self.config:
            self.config['price_history'] = []

        self.config['price_history'].append(history_entry)

        # Keep only last 100 entries
        if len(self.config['price_history']) > 100:
            self.config['price_history'] = self.config['price_history'][-100:]

        self.save_config()

    def get_price_history(self) -> List[Dict]:
        """Get price history"""
        return self.config.get('price_history', [])

    def check_price_drop(self, current_results: List[Dict]) -> Optional[Dict]:
        """Check if there's been a significant price drop"""
        if not current_results:
            return None

        history = self.get_price_history()
        if len(history) < 2:
            return None

        current_lowest = min(r['price'] for r in current_results if r['price'] > 0)
        previous_lowest = history[-2].get('lowest_price', 0)

        if previous_lowest <= 0:
            return None

        threshold = self.config.get('email_settings', {}).get('price_drop_threshold_percent', 5)
        drop_percent = ((previous_lowest - current_lowest) / previous_lowest) * 100

        if drop_percent >= threshold:
            return {
                'previous_price': previous_lowest,
                'current_price': current_lowest,
                'drop_percent': drop_percent,
                'best_deal': min(current_results, key=lambda x: x.get('price', float('inf')))
            }

        return None

    def format_results(self, results: List[Dict]) -> str:
        """Format results for display"""
        if not results:
            return "No results found."

        output = []
        output.append(f"\n{'='*60}")
        output.append(f"  RESULTS - Found {len(results)} MacBook(s)")
        output.append(f"{'='*60}\n")

        for i, result in enumerate(results[:10], 1):  # Top 10
            price_str = f"${result['price']:,.2f}" if result['price'] > 0 else "Price N/A"
            stock_str = "In Stock" if result.get('in_stock', True) else "Out of Stock"

            output.append(f"{i}. {result['site']}")
            output.append(f"   {result['name'][:70]}...")
            output.append(f"   Price: {price_str} | {stock_str}")
            output.append(f"   URL: {result['url'][:60]}...")
            output.append("")

        if results:
            lowest = min(r['price'] for r in results if r['price'] > 0)
            output.append(f"\n{'='*60}")
            output.append(f"  LOWEST PRICE: ${lowest:,.2f}")
            output.append(f"{'='*60}\n")

        return "\n".join(output)


def main():
    """Run scraper manually"""
    manager = ScraperManager()
    results = manager.scrape_all()
    print(manager.format_results(results))

    # Check for price drops
    price_drop = manager.check_price_drop(results)
    if price_drop:
        print(f"\n*** PRICE DROP ALERT! ***")
        print(f"Price dropped {price_drop['drop_percent']:.1f}%")
        print(f"From ${price_drop['previous_price']:,.2f} to ${price_drop['current_price']:,.2f}")


if __name__ == "__main__":
    main()
