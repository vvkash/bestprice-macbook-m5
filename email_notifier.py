import os
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path

from chart_generator import ChartGenerator


class EmailNotifier:
    """Handles email notifications for price alerts with visual charts"""

    def __init__(self, config_path: str = "config.json"):
        # Get credentials from environment variables (set in GitHub Secrets)
        self.smtp_server = os.environ.get('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.environ.get('SMTP_PORT', '587'))
        self.sender_email = os.environ.get('SENDER_EMAIL', '')
        self.sender_password = os.environ.get('SENDER_PASSWORD', '')
        self.recipient_email = os.environ.get('RECIPIENT_EMAIL', '')
        self.config_path = Path(config_path)
        self.chart_gen = ChartGenerator()

    def _load_config(self) -> dict:
        """Load config to get price history"""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                return json.load(f)
        return {}

    def is_configured(self) -> bool:
        """Check if email is properly configured"""
        return bool(self.sender_email and self.sender_password and self.recipient_email)

    def send_price_alert(self, results: List[Dict], price_drop: Optional[Dict] = None) -> bool:
        """Send price alert email with charts"""
        if not self.is_configured():
            print("Email not configured. Set SENDER_EMAIL, SENDER_PASSWORD, and RECIPIENT_EMAIL environment variables.")
            return False

        try:
            config = self._load_config()
            price_history = config.get('price_history', [])

            msg = MIMEMultipart('alternative')
            msg['Subject'] = self._build_subject(results, price_drop)
            msg['From'] = self.sender_email
            msg['To'] = self.recipient_email

            # Create email body
            text_body = self._build_text_body(results, price_drop, price_history)
            html_body = self._build_html_body(results, price_drop, price_history)

            msg.attach(MIMEText(text_body, 'plain'))
            msg.attach(MIMEText(html_body, 'html'))

            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)

            print(f"Email sent successfully to {self.recipient_email}")
            return True

        except Exception as e:
            print(f"Failed to send email: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _build_subject(self, results: List[Dict], price_drop: Optional[Dict]) -> str:
        """Build email subject line"""
        if price_drop:
            savings = price_drop['previous_price'] - price_drop['current_price']
            return f"Price Drop Alert! Save ${savings:.2f} on MacBook"

        if results:
            lowest = min(r['price'] for r in results if r['price'] > 0)
            return f"MacBook Price Update - Best Price: ${lowest:,.2f}"

        return "MacBook Price Tracker Update"

    def _build_text_body(self, results: List[Dict], price_drop: Optional[Dict],
                         price_history: List[Dict]) -> str:
        """Build plain text email body"""
        lines = []
        lines.append("=" * 50)
        lines.append("MacBook Price Tracker Report")
        lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("=" * 50)
        lines.append("")

        # Trend summary
        trend = self.chart_gen.get_trend_summary(price_history)
        if trend['data_points'] > 1:
            lines.append("PRICE TREND SUMMARY")
            lines.append("-" * 30)
            lines.append(f"Current Price: ${trend['current']:,.2f}")
            lines.append(f"First Recorded: ${trend['first_recorded']:,.2f}")
            lines.append(f"Total Change: ${trend['total_change_amount']:+,.2f} ({trend['total_change_percent']:+.1f}%)")
            lines.append(f"Lowest Ever: ${trend['lowest_ever']:,.2f}")
            lines.append(f"Highest Ever: ${trend['highest_ever']:,.2f}")
            lines.append(f"Average: ${trend['average']:,.2f}")
            lines.append(f"Data Points: {trend['data_points']}")
            lines.append("")

        if price_drop:
            lines.append("*** PRICE DROP ALERT! ***")
            lines.append(f"Price dropped {price_drop['drop_percent']:.1f}%!")
            lines.append(f"Previous: ${price_drop['previous_price']:,.2f}")
            lines.append(f"Current: ${price_drop['current_price']:,.2f}")
            lines.append(f"You save: ${price_drop['previous_price'] - price_drop['current_price']:,.2f}")
            lines.append("")

        if results:
            lines.append(f"CURRENT PRICES ({len(results)} stores)")
            lines.append("-" * 30)

            for i, result in enumerate(sorted(results, key=lambda x: x['price'])[:10], 1):
                price_str = f"${result['price']:,.2f}" if result['price'] > 0 else "N/A"
                stock = "In Stock" if result.get('in_stock', True) else "Out of Stock"
                lines.append(f"{i}. {result['site']}: {price_str} ({stock})")
                lines.append(f"   {result['url']}")
                lines.append("")

            lowest = min(r['price'] for r in results if r['price'] > 0)
            best = next(r for r in results if r['price'] == lowest)
            lines.append("=" * 50)
            lines.append(f"BEST DEAL: ${lowest:,.2f} at {best['site']}")
            lines.append(f"Link: {best['url']}")
            lines.append("=" * 50)
        else:
            lines.append("No matching MacBooks found in this scan.")

        return "\n".join(lines)

    def _build_html_body(self, results: List[Dict], price_drop: Optional[Dict],
                         price_history: List[Dict]) -> str:
        """Build beautiful HTML email body with charts"""

        # Generate chart URLs
        trend_chart_url = self.chart_gen.generate_price_trend_url(price_history)
        store_chart_url = self.chart_gen.generate_store_comparison_url(results)
        history_chart_url = self.chart_gen.generate_price_history_by_store_url(price_history)

        # Get trend summary
        trend = self.chart_gen.get_trend_summary(price_history)

        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        * {{ box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            margin: 0;
            padding: 0;
            background: #f0f2f5;
            color: #1a1a2e;
        }}
        .container {{
            max-width: 650px;
            margin: 0 auto;
            background: white;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px 25px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 28px;
            font-weight: 700;
        }}
        .header p {{
            margin: 8px 0 0 0;
            opacity: 0.9;
            font-size: 14px;
        }}
        .content {{
            padding: 25px;
        }}
        .alert-box {{
            background: linear-gradient(135deg, #ff6b6b 0%, #ee5a24 100%);
            color: white;
            padding: 20px;
            border-radius: 12px;
            margin-bottom: 25px;
            text-align: center;
        }}
        .alert-box h2 {{
            margin: 0 0 10px 0;
            font-size: 22px;
        }}
        .alert-box .savings {{
            font-size: 36px;
            font-weight: 700;
            margin: 10px 0;
        }}
        .section {{
            margin-bottom: 25px;
        }}
        .section-title {{
            font-size: 18px;
            font-weight: 600;
            color: #333;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #667eea;
        }}
        .chart-container {{
            background: #fafafa;
            border-radius: 12px;
            padding: 15px;
            margin-bottom: 20px;
            text-align: center;
        }}
        .chart-container img {{
            max-width: 100%;
            height: auto;
            border-radius: 8px;
        }}
        .stats-grid {{
            display: table;
            width: 100%;
            border-collapse: separate;
            border-spacing: 10px;
        }}
        .stats-row {{
            display: table-row;
        }}
        .stat-box {{
            display: table-cell;
            background: #f8f9fa;
            padding: 15px;
            border-radius: 10px;
            text-align: center;
            width: 33%;
        }}
        .stat-value {{
            font-size: 24px;
            font-weight: 700;
            color: #667eea;
        }}
        .stat-value.positive {{ color: #2ecc71; }}
        .stat-value.negative {{ color: #e74c3c; }}
        .stat-label {{
            font-size: 12px;
            color: #666;
            margin-top: 5px;
            text-transform: uppercase;
        }}
        .product-card {{
            background: #fff;
            border: 1px solid #e1e4e8;
            border-radius: 12px;
            padding: 18px;
            margin-bottom: 12px;
            transition: box-shadow 0.2s;
        }}
        .product-card:hover {{
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }}
        .product-card.best {{
            border: 2px solid #2ecc71;
            background: linear-gradient(to right, #f0fff4, #fff);
        }}
        .product-header {{
            display: table;
            width: 100%;
        }}
        .product-site {{
            display: table-cell;
            font-size: 12px;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        .product-stock {{
            display: table-cell;
            text-align: right;
            font-size: 12px;
        }}
        .stock-in {{ color: #2ecc71; }}
        .stock-out {{ color: #e74c3c; }}
        .product-price {{
            font-size: 32px;
            font-weight: 700;
            color: #2ecc71;
            margin: 8px 0;
        }}
        .product-name {{
            font-size: 14px;
            color: #444;
            margin-bottom: 12px;
            line-height: 1.4;
        }}
        .product-link {{
            display: inline-block;
            background: #667eea;
            color: white;
            text-decoration: none;
            padding: 10px 20px;
            border-radius: 6px;
            font-size: 14px;
            font-weight: 500;
        }}
        .product-link:hover {{
            background: #5a6fd6;
        }}
        .best-deal-banner {{
            background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%);
            color: white;
            padding: 25px;
            border-radius: 12px;
            text-align: center;
            margin-top: 25px;
        }}
        .best-deal-banner h3 {{
            margin: 0 0 10px 0;
            font-size: 18px;
        }}
        .best-deal-banner .price {{
            font-size: 42px;
            font-weight: 700;
            margin: 10px 0;
        }}
        .best-deal-banner .store {{
            font-size: 16px;
            opacity: 0.9;
            margin-bottom: 15px;
        }}
        .best-deal-banner a {{
            display: inline-block;
            background: white;
            color: #2ecc71;
            text-decoration: none;
            padding: 12px 30px;
            border-radius: 25px;
            font-weight: 600;
        }}
        .footer {{
            background: #f8f9fa;
            padding: 20px;
            text-align: center;
            font-size: 12px;
            color: #666;
        }}
        .trend-indicator {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
        }}
        .trend-down {{ background: #d4edda; color: #155724; }}
        .trend-up {{ background: #f8d7da; color: #721c24; }}
        .trend-stable {{ background: #fff3cd; color: #856404; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>MacBook Price Tracker</h1>
            <p>{datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
        </div>

        <div class="content">
"""

        # Price Drop Alert
        if price_drop:
            savings = price_drop['previous_price'] - price_drop['current_price']
            html += f"""
            <div class="alert-box">
                <h2>Price Drop Alert!</h2>
                <div class="savings">-${savings:,.2f}</div>
                <p>
                    <s style="opacity: 0.7;">${price_drop['previous_price']:,.2f}</s>
                    &nbsp;&rarr;&nbsp;
                    <strong>${price_drop['current_price']:,.2f}</strong>
                </p>
                <p>That's a <strong>{price_drop['drop_percent']:.1f}%</strong> price drop!</p>
            </div>
"""

        # Trend Summary Stats
        if trend['data_points'] > 1:
            trend_class = 'trend-down' if trend['total_change_amount'] < 0 else ('trend-up' if trend['total_change_amount'] > 0 else 'trend-stable')
            trend_text = 'Prices Dropping' if trend['total_change_amount'] < 0 else ('Prices Rising' if trend['total_change_amount'] > 0 else 'Stable')
            trend_arrow = '↓' if trend['total_change_amount'] < 0 else ('↑' if trend['total_change_amount'] > 0 else '→')

            value_class = 'positive' if trend['total_change_amount'] < 0 else ('negative' if trend['total_change_amount'] > 0 else '')

            html += f"""
            <div class="section">
                <div class="section-title">
                    Price Trend Since First Scan
                    <span class="trend-indicator {trend_class}">{trend_arrow} {trend_text}</span>
                </div>

                <div class="stats-grid">
                    <div class="stats-row">
                        <div class="stat-box">
                            <div class="stat-value">${trend['current']:,.0f}</div>
                            <div class="stat-label">Current Best</div>
                        </div>
                        <div class="stat-box">
                            <div class="stat-value {value_class}">${trend['total_change_amount']:+,.0f}</div>
                            <div class="stat-label">Change ({trend['total_change_percent']:+.1f}%)</div>
                        </div>
                        <div class="stat-box">
                            <div class="stat-value">${trend['lowest_ever']:,.0f}</div>
                            <div class="stat-label">Lowest Ever</div>
                        </div>
                    </div>
                </div>

                <div class="chart-container">
                    <img src="{trend_chart_url}" alt="Price Trend Chart" />
                </div>
            </div>
"""

        # Store Comparison Chart
        if results:
            html += f"""
            <div class="section">
                <div class="section-title">Price Comparison by Store</div>
                <div class="chart-container">
                    <img src="{store_chart_url}" alt="Store Comparison Chart" />
                </div>
            </div>
"""

        # Price History by Store (if enough data)
        if len(price_history) > 2:
            html += f"""
            <div class="section">
                <div class="section-title">Historical Prices by Store</div>
                <div class="chart-container">
                    <img src="{history_chart_url}" alt="Price History by Store" />
                </div>
            </div>
"""

        # Product Listings
        if results:
            sorted_results = sorted([r for r in results if r['price'] > 0], key=lambda x: x['price'])
            lowest_price = sorted_results[0]['price'] if sorted_results else 0

            html += """
            <div class="section">
                <div class="section-title">All Current Prices</div>
"""
            for i, result in enumerate(sorted_results[:8]):
                is_best = result['price'] == lowest_price
                card_class = "product-card best" if is_best else "product-card"
                stock_class = "stock-in" if result.get('in_stock', True) else "stock-out"
                stock_text = "In Stock" if result.get('in_stock', True) else "Out of Stock"
                best_badge = '<span style="background:#2ecc71;color:white;padding:2px 8px;border-radius:4px;font-size:11px;margin-left:8px;">BEST PRICE</span>' if is_best else ''

                html += f"""
                <div class="{card_class}">
                    <div class="product-header">
                        <span class="product-site">{result['site']}{best_badge}</span>
                        <span class="product-stock {stock_class}">{stock_text}</span>
                    </div>
                    <div class="product-price">${result['price']:,.2f}</div>
                    <div class="product-name">{result['name'][:100]}</div>
                    <a href="{result['url']}" class="product-link">View Deal &rarr;</a>
                </div>
"""
            html += "</div>"

            # Best Deal Banner
            best = sorted_results[0]
            html += f"""
            <div class="best-deal-banner">
                <h3>Best Deal Found</h3>
                <div class="price">${best['price']:,.2f}</div>
                <div class="store">at {best['site']}</div>
                <a href="{best['url']}">Get This Deal &rarr;</a>
            </div>
"""
        else:
            html += """
            <div class="section">
                <p style="text-align: center; color: #666;">No matching MacBooks found in this scan. We'll keep checking!</p>
            </div>
"""

        html += f"""
        </div>

        <div class="footer">
            <p>MacBook Price Tracker | Runs every 6 hours</p>
            <p>Data points collected: {trend['data_points']}</p>
        </div>
    </div>
</body>
</html>
"""
        return html


def main():
    """Test email notification"""
    notifier = EmailNotifier()

    if not notifier.is_configured():
        print("Email not configured. Please set environment variables:")
        print("  SENDER_EMAIL - Your Gmail address")
        print("  SENDER_PASSWORD - Your Gmail App Password")
        print("  RECIPIENT_EMAIL - Where to send alerts")
        return

    # Test with dummy data
    test_results = [
        {'name': 'MacBook Pro 14" M5 Pro 16GB 512GB', 'price': 1999.00, 'url': 'https://apple.com', 'site': 'Apple Store', 'in_stock': True},
        {'name': 'MacBook Pro 14" M5 Pro 16GB 512GB', 'price': 1949.00, 'url': 'https://bestbuy.com', 'site': 'Best Buy', 'in_stock': True},
        {'name': 'MacBook Pro 14" M5 Pro 16GB 512GB', 'price': 1899.00, 'url': 'https://costco.com', 'site': 'Costco', 'in_stock': True},
    ]

    notifier.send_price_alert(test_results)


if __name__ == "__main__":
    main()
