"""
Chart Generator for Price Trends
Uses QuickChart.io (free, no signup required) to generate chart images for emails.
"""

import urllib.parse
import json
from datetime import datetime
from typing import List, Dict, Optional


class ChartGenerator:
    """Generates chart URLs using QuickChart.io API"""

    BASE_URL = "https://quickchart.io/chart"

    # Color palette for stores
    STORE_COLORS = {
        'Apple Store': '#555555',
        'Apple Education': '#00C853',
        'Best Buy': '#0046BE',
        'Amazon': '#FF9900',
        'Costco': '#E31837',
        'B&H Photo': '#000000',
        'Adorama': '#ED1C24',
        'Micro Center': '#CF202F',
    }

    def generate_price_trend_url(self, price_history: List[Dict], width: int = 600, height: int = 300) -> str:
        """
        Generate a line chart showing price trends over time.
        Returns a URL that renders as an image.
        """
        if not price_history or len(price_history) < 2:
            return self._generate_no_data_chart(width, height)

        # Extract dates and lowest prices
        labels = []
        data = []

        for entry in price_history[-30:]:  # Last 30 data points
            timestamp = entry.get('timestamp', '')
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    labels.append(dt.strftime('%m/%d'))
                except:
                    labels.append('')

            lowest = entry.get('lowest_price', 0)
            data.append(lowest if lowest > 0 else None)

        chart_config = {
            "type": "line",
            "data": {
                "labels": labels,
                "datasets": [{
                    "label": "Lowest Price",
                    "data": data,
                    "fill": True,
                    "backgroundColor": "rgba(102, 126, 234, 0.1)",
                    "borderColor": "#667eea",
                    "borderWidth": 3,
                    "pointBackgroundColor": "#667eea",
                    "pointBorderColor": "#fff",
                    "pointBorderWidth": 2,
                    "pointRadius": 4,
                    "tension": 0.3
                }]
            },
            "options": {
                "responsive": True,
                "plugins": {
                    "title": {
                        "display": True,
                        "text": "Price Trend",
                        "font": {"size": 16, "weight": "bold"},
                        "color": "#333"
                    },
                    "legend": {
                        "display": False
                    }
                },
                "scales": {
                    "y": {
                        "beginAtZero": False,
                        "ticks": {
                            "callback": "function(value) { return '$' + value.toLocaleString(); }"
                        },
                        "grid": {
                            "color": "rgba(0,0,0,0.05)"
                        }
                    },
                    "x": {
                        "grid": {
                            "display": False
                        }
                    }
                }
            }
        }

        return self._build_chart_url(chart_config, width, height)

    def generate_store_comparison_url(self, current_results: List[Dict], width: int = 600, height: int = 250) -> str:
        """
        Generate a horizontal bar chart comparing prices across stores.
        """
        if not current_results:
            return self._generate_no_data_chart(width, height)

        # Sort by price and take top stores
        sorted_results = sorted(
            [r for r in current_results if r.get('price', 0) > 0],
            key=lambda x: x['price']
        )[:8]

        if not sorted_results:
            return self._generate_no_data_chart(width, height)

        labels = [r['site'] for r in sorted_results]
        data = [r['price'] for r in sorted_results]
        colors = [self.STORE_COLORS.get(r['site'], '#667eea') for r in sorted_results]

        # Highlight the lowest price
        bg_colors = []
        for i, price in enumerate(data):
            if i == 0:  # Lowest price
                bg_colors.append('#2ecc71')  # Green for best deal
            else:
                bg_colors.append(colors[i] + '99')  # Add transparency

        chart_config = {
            "type": "bar",
            "data": {
                "labels": labels,
                "datasets": [{
                    "label": "Price",
                    "data": data,
                    "backgroundColor": bg_colors,
                    "borderColor": colors,
                    "borderWidth": 2,
                    "borderRadius": 4
                }]
            },
            "options": {
                "indexAxis": "y",
                "responsive": True,
                "plugins": {
                    "title": {
                        "display": True,
                        "text": "Price by Store",
                        "font": {"size": 16, "weight": "bold"},
                        "color": "#333"
                    },
                    "legend": {
                        "display": False
                    }
                },
                "scales": {
                    "x": {
                        "beginAtZero": False,
                        "ticks": {
                            "callback": "function(value) { return '$' + value.toLocaleString(); }"
                        },
                        "grid": {
                            "color": "rgba(0,0,0,0.05)"
                        }
                    },
                    "y": {
                        "grid": {
                            "display": False
                        }
                    }
                }
            }
        }

        return self._build_chart_url(chart_config, width, height)

    def generate_price_history_by_store_url(self, price_history: List[Dict], width: int = 600, height: int = 350) -> str:
        """
        Generate a multi-line chart showing price history for each store.
        """
        if not price_history or len(price_history) < 2:
            return self._generate_no_data_chart(width, height)

        # Collect all stores and their prices over time
        stores = {}
        labels = []

        for entry in price_history[-20:]:  # Last 20 data points
            timestamp = entry.get('timestamp', '')
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    labels.append(dt.strftime('%m/%d'))
                except:
                    continue

            prices = entry.get('prices', {})
            for store, price in prices.items():
                if store not in stores:
                    stores[store] = []
                stores[store].append(price if price > 0 else None)

        # Pad shorter arrays
        max_len = len(labels)
        for store in stores:
            while len(stores[store]) < max_len:
                stores[store].insert(0, None)

        # Create datasets
        datasets = []
        for store, prices in stores.items():
            color = self.STORE_COLORS.get(store, '#667eea')
            datasets.append({
                "label": store,
                "data": prices,
                "borderColor": color,
                "backgroundColor": color + "20",
                "borderWidth": 2,
                "pointRadius": 3,
                "tension": 0.3,
                "fill": False
            })

        chart_config = {
            "type": "line",
            "data": {
                "labels": labels,
                "datasets": datasets
            },
            "options": {
                "responsive": True,
                "plugins": {
                    "title": {
                        "display": True,
                        "text": "Price History by Store",
                        "font": {"size": 16, "weight": "bold"},
                        "color": "#333"
                    },
                    "legend": {
                        "display": True,
                        "position": "bottom",
                        "labels": {
                            "usePointStyle": True,
                            "boxWidth": 8
                        }
                    }
                },
                "scales": {
                    "y": {
                        "beginAtZero": False,
                        "ticks": {
                            "callback": "function(value) { return '$' + value.toLocaleString(); }"
                        }
                    }
                }
            }
        }

        return self._build_chart_url(chart_config, width, height)

    def generate_savings_gauge_url(self, current_price: float, original_price: float, width: int = 200, height: int = 200) -> str:
        """
        Generate a gauge/donut chart showing savings percentage.
        """
        if original_price <= 0 or current_price <= 0:
            return ""

        savings_percent = ((original_price - current_price) / original_price) * 100
        savings_percent = max(0, min(100, savings_percent))  # Clamp to 0-100

        chart_config = {
            "type": "doughnut",
            "data": {
                "datasets": [{
                    "data": [savings_percent, 100 - savings_percent],
                    "backgroundColor": ["#2ecc71", "#ecf0f1"],
                    "borderWidth": 0
                }]
            },
            "options": {
                "circumference": 180,
                "rotation": 270,
                "cutout": "75%",
                "plugins": {
                    "title": {
                        "display": True,
                        "text": f"{savings_percent:.1f}% OFF",
                        "font": {"size": 18, "weight": "bold"},
                        "color": "#2ecc71",
                        "position": "bottom"
                    },
                    "legend": {
                        "display": False
                    }
                }
            }
        }

        return self._build_chart_url(chart_config, width, height)

    def _build_chart_url(self, config: dict, width: int, height: int) -> str:
        """Build the QuickChart URL"""
        chart_json = json.dumps(config)
        encoded = urllib.parse.quote(chart_json)
        return f"{self.BASE_URL}?c={encoded}&w={width}&h={height}&bkg=white"

    def _generate_no_data_chart(self, width: int, height: int) -> str:
        """Generate a placeholder chart when no data is available"""
        config = {
            "type": "bar",
            "data": {
                "labels": ["No data yet"],
                "datasets": [{
                    "data": [0],
                    "backgroundColor": "#ddd"
                }]
            },
            "options": {
                "plugins": {
                    "title": {
                        "display": True,
                        "text": "Collecting price data...",
                        "color": "#999"
                    },
                    "legend": {"display": False}
                }
            }
        }
        return self._build_chart_url(config, width, height)

    def get_trend_summary(self, price_history: List[Dict]) -> Dict:
        """
        Analyze price history and return trend summary.
        """
        if not price_history or len(price_history) < 2:
            return {
                'trend': 'unknown',
                'change_amount': 0,
                'change_percent': 0,
                'lowest_ever': 0,
                'highest_ever': 0,
                'average': 0,
                'data_points': len(price_history) if price_history else 0
            }

        prices = [h.get('lowest_price', 0) for h in price_history if h.get('lowest_price', 0) > 0]

        if len(prices) < 2:
            return {
                'trend': 'unknown',
                'change_amount': 0,
                'change_percent': 0,
                'lowest_ever': prices[0] if prices else 0,
                'highest_ever': prices[0] if prices else 0,
                'average': prices[0] if prices else 0,
                'data_points': len(prices)
            }

        current = prices[-1]
        previous = prices[-2]
        first = prices[0]

        change_amount = current - previous
        change_percent = ((current - previous) / previous) * 100 if previous > 0 else 0

        total_change = current - first
        total_change_percent = ((current - first) / first) * 100 if first > 0 else 0

        if change_amount < -10:
            trend = 'dropping'
        elif change_amount > 10:
            trend = 'rising'
        else:
            trend = 'stable'

        return {
            'trend': trend,
            'change_amount': change_amount,
            'change_percent': change_percent,
            'total_change_amount': total_change,
            'total_change_percent': total_change_percent,
            'lowest_ever': min(prices),
            'highest_ever': max(prices),
            'average': sum(prices) / len(prices),
            'current': current,
            'first_recorded': first,
            'data_points': len(prices)
        }
