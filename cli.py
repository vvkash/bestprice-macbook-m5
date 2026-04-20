#!/usr/bin/env python3
"""
MacBook Price Tracker CLI
Configure preferences and run the price tracker manually.
"""

import json
import sys
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')


def clear_screen():
    print("\033[H\033[J", end="")


def print_header():
    print("""
+---------------------------------------------------------------+
|            MacBook Price Tracker - Configuration              |
+---------------------------------------------------------------+
""")


def load_config():
    config_path = Path("config.json")
    if config_path.exists():
        with open(config_path, 'r') as f:
            return json.load(f)
    return {}


def save_config(config):
    with open("config.json", 'w') as f:
        json.dump(config, f, indent=2)


def get_choice(prompt: str, options: list, current: str = None) -> str:
    """Get user choice from list of options"""
    print(f"\n{prompt}")
    for i, opt in enumerate(options, 1):
        marker = " <-- current" if opt == current else ""
        print(f"  {i}. {opt}{marker}")

    while True:
        try:
            choice = input("\nEnter number (or press Enter for current): ").strip()
            if not choice and current:
                return current
            idx = int(choice) - 1
            if 0 <= idx < len(options):
                return options[idx]
            print("Invalid choice. Try again.")
        except ValueError:
            print("Please enter a number.")


def configure_macbook():
    """Interactive MacBook configuration"""
    clear_screen()
    print_header()
    print("Let's configure your MacBook preferences!\n")

    config = load_config()
    prefs = config.get('macbook_preferences', {})
    options = config.get('available_options', {})

    # Model selection
    model = get_choice(
        "Which MacBook model are you looking for?",
        options.get('model', ['air', 'pro']),
        prefs.get('model')
    )

    # Chip selection
    chip = get_choice(
        "Which chip?",
        options.get('chip', ['m5', 'm5_pro', 'm5_max']),
        prefs.get('chip')
    )

    # Screen size
    if model == 'air':
        sizes = ['13', '15']
    else:
        sizes = ['14', '16']

    screen_size = get_choice(
        "Screen size?",
        sizes,
        prefs.get('screen_size')
    )

    # RAM
    ram = get_choice(
        "How much RAM (GB)?",
        options.get('ram', ['8', '16', '24', '32', '64', '128']),
        prefs.get('ram')
    )

    # Storage
    storage = get_choice(
        "Storage (GB)?",
        options.get('storage', ['256', '512', '1024', '2048', '4096']),
        prefs.get('storage')
    )

    # Color
    color = get_choice(
        "Preferred color?",
        options.get('color', ['any', 'silver', 'space_gray', 'midnight', 'starlight', 'space_black']),
        prefs.get('color')
    )

    # Save preferences
    config['macbook_preferences'] = {
        'model': model,
        'chip': chip,
        'screen_size': screen_size,
        'ram': ram,
        'storage': storage,
        'color': color
    }
    save_config(config)

    print("\n" + "="*50)
    print("[OK] Configuration saved!")
    print("="*50)
    print(f"\nYour MacBook preferences:")
    print(f"  Model: MacBook {model.title()}")
    print(f"  Chip: {chip.upper().replace('_', ' ')}")
    print(f"  Screen: {screen_size}\"")
    print(f"  RAM: {ram}GB")
    print(f"  Storage: {storage}GB")
    print(f"  Color: {color.replace('_', ' ').title()}")


def configure_email():
    """Configure email notifications"""
    clear_screen()
    print_header()
    print("Email Notification Setup\n")
    print("Note: For Gmail, you need to create an App Password:")
    print("1. Go to Google Account -> Security -> 2-Step Verification")
    print("2. At the bottom, click 'App passwords'")
    print("3. Create a new app password for 'Mail'\n")

    config = load_config()
    email_settings = config.get('email_settings', {})

    recipient = input(f"Your email address [{email_settings.get('recipient', '')}]: ").strip()
    if recipient:
        email_settings['recipient'] = recipient

    threshold = input(f"Price drop alert threshold % [{email_settings.get('price_drop_threshold_percent', 5)}]: ").strip()
    if threshold:
        try:
            email_settings['price_drop_threshold_percent'] = int(threshold)
        except ValueError:
            pass

    config['email_settings'] = email_settings
    save_config(config)

    print("\n[OK] Email settings saved!")
    print("\nIMPORTANT: You'll also need to set these environment variables")
    print("(or GitHub Secrets if using GitHub Actions):")
    print("  SENDER_EMAIL - Your Gmail address")
    print("  SENDER_PASSWORD - Your Gmail App Password")
    print(f"  RECIPIENT_EMAIL - {email_settings.get('recipient', 'your email')}")


def run_scraper():
    """Run the scraper manually"""
    clear_screen()
    print_header()
    print("Running price scraper...\n")

    try:
        from scraper_manager import ScraperManager
        from email_notifier import EmailNotifier

        manager = ScraperManager()
        results = manager.scrape_all()
        print(manager.format_results(results))

        # Check for price drops
        price_drop = manager.check_price_drop(results)

        # Send email if configured
        notifier = EmailNotifier()
        if notifier.is_configured():
            if price_drop or results:
                print("\nSending email notification...")
                notifier.send_price_alert(results, price_drop)
        else:
            print("\nEmail not configured. Run 'py cli.py email' to set up.")

    except Exception as e:
        print(f"Error running scraper: {e}")
        import traceback
        traceback.print_exc()


def show_history():
    """Show price history"""
    clear_screen()
    print_header()
    print("Price History\n")

    config = load_config()
    history = config.get('price_history', [])

    if not history:
        print("No price history yet. Run the scraper first!")
        return

    print(f"{'Date':<20} {'Lowest Price':<15} {'# Results'}")
    print("-" * 50)

    for entry in history[-20:]:  # Last 20 entries
        timestamp = entry.get('timestamp', '')[:16]
        lowest = entry.get('lowest_price', 0)
        count = entry.get('results_count', 0)
        print(f"{timestamp:<20} ${lowest:<14,.2f} {count}")


def show_help():
    """Show help message"""
    print("""
MacBook Price Tracker CLI

Usage: py cli.py [command]

Commands:
  config    - Configure MacBook preferences (model, chip, RAM, etc.)
  email     - Configure email notifications
  run       - Run the price scraper manually
  history   - Show price history
  help      - Show this help message

Examples:
  py cli.py config   # Set up your MacBook preferences
  py cli.py run      # Run the scraper now
  py cli.py email    # Set up email alerts

For automated scraping, push this to GitHub and enable GitHub Actions.
The scraper will run every 6 hours automatically!
""")


def main_menu():
    """Show main menu"""
    clear_screen()
    print_header()

    config = load_config()
    prefs = config.get('macbook_preferences', {})

    if prefs:
        print("Current configuration:")
        print(f"  MacBook {prefs.get('model', 'Pro').title()} with {prefs.get('chip', 'M5').upper().replace('_', ' ')}")
        print(f"  {prefs.get('screen_size', '14')}\" | {prefs.get('ram', '16')}GB RAM | {prefs.get('storage', '512')}GB Storage")
    else:
        print("No configuration yet. Run 'config' to set up.")

    print("""
What would you like to do?

  1. Configure MacBook preferences
  2. Configure email notifications
  3. Run price scraper now
  4. View price history
  5. Exit
""")

    choice = input("Enter choice (1-5): ").strip()

    if choice == '1':
        configure_macbook()
    elif choice == '2':
        configure_email()
    elif choice == '3':
        run_scraper()
    elif choice == '4':
        show_history()
    elif choice == '5':
        print("\nGoodbye!")
        sys.exit(0)
    else:
        print("Invalid choice.")

    input("\nPress Enter to continue...")
    main_menu()


def main():
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        if command == 'config':
            configure_macbook()
        elif command == 'email':
            configure_email()
        elif command == 'run':
            run_scraper()
        elif command == 'history':
            show_history()
        elif command in ['help', '-h', '--help']:
            show_help()
        else:
            print(f"Unknown command: {command}")
            show_help()
    else:
        main_menu()


if __name__ == "__main__":
    main()
