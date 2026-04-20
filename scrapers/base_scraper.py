import requests
from abc import ABC, abstractmethod
from typing import Optional, Dict, List
import time
import random

class BaseScraper(ABC):
    """Base class for all site scrapers"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        })

    @property
    @abstractmethod
    def site_name(self) -> str:
        """Return the name of the site"""
        pass

    @abstractmethod
    def search_macbook(self, model: str, chip: str, screen_size: str,
                       ram: str, storage: str, color: str) -> List[Dict]:
        """
        Search for MacBook with given specifications.
        Returns list of dicts with: name, price, url, in_stock, specs
        """
        pass

    def _random_delay(self, min_sec: float = 1.0, max_sec: float = 3.0):
        """Add random delay to avoid rate limiting"""
        time.sleep(random.uniform(min_sec, max_sec))

    def _safe_request(self, url: str, max_retries: int = 3) -> Optional[requests.Response]:
        """Make a request with retry logic"""
        for attempt in range(max_retries):
            try:
                self._random_delay()
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response
            except requests.RequestException as e:
                print(f"[{self.site_name}] Request failed (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
        return None
