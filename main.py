#!/usr/bin/env python3
"""
MacBook Price Tracker - Main Entry Point
Runs the scraper and sends email notifications.
Used by GitHub Actions for scheduled runs.
"""

import sys
from scraper_manager import ScraperManager
from email_notifier import EmailNotifier


def main():
    print("=" * 60)
    print("  MacBook Price Tracker")
    print("=" * 60)

    # Initialize components
    manager = ScraperManager()
    notifier = EmailNotifier()

    # Run scraper
    print("\nStarting price scrape...")
    results = manager.scrape_all()

    # Display results
    print(manager.format_results(results))

    if not results:
        print("No results found. Check your configuration.")
        return 1

    # Check for price drops
    price_drop = manager.check_price_drop(results)

    if price_drop:
        print("\n" + "=" * 60)
        print("  🔥 PRICE DROP DETECTED!")
        print("=" * 60)
        print(f"  Previous: ${price_drop['previous_price']:,.2f}")
        print(f"  Current:  ${price_drop['current_price']:,.2f}")
        print(f"  Savings:  ${price_drop['previous_price'] - price_drop['current_price']:,.2f} ({price_drop['drop_percent']:.1f}%)")
        print("=" * 60)

    # Send email notification
    if notifier.is_configured():
        print("\nSending email notification...")
        success = notifier.send_price_alert(results, price_drop)
        if success:
            print("✅ Email sent successfully!")
        else:
            print("❌ Failed to send email.")
    else:
        print("\n⚠️  Email not configured. Set environment variables to enable notifications:")
        print("   SENDER_EMAIL, SENDER_PASSWORD, RECIPIENT_EMAIL")

    # Summary
    if results:
        lowest = min(r['price'] for r in results if r['price'] > 0)
        best = next(r for r in results if r['price'] == lowest)
        print("\n" + "=" * 60)
        print(f"  Best Price: ${lowest:,.2f} at {best['site']}")
        print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
