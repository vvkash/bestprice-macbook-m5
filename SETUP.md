# MacBook Price Tracker - Setup Guide

This tool scrapes major retailers for MacBook prices every 6 hours and emails you the best deals. It runs **completely free** using GitHub Actions.

## Quick Start (5 minutes)

### Step 1: Configure Your MacBook Preferences

Run the CLI to set up what MacBook you're looking for:

```bash
cd macbook-price-tracker
pip install -r requirements.txt
python cli.py config
```

This will ask you:
- **Model**: Air or Pro
- **Chip**: M5, M5 Pro, or M5 Max
- **Screen Size**: 13", 14", 15", or 16"
- **RAM**: 8GB to 128GB
- **Storage**: 256GB to 8TB
- **Color**: Any, Silver, Space Gray, etc.

### Step 2: Create a GitHub Repository

1. Go to [github.com/new](https://github.com/new)
2. Name it `macbook-price-tracker`
3. Make it **Public** (required for free GitHub Actions)
4. Don't initialize with README

### Step 3: Push Your Code

```bash
cd macbook-price-tracker
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/macbook-price-tracker.git
git push -u origin main
```

### Step 4: Set Up Email Notifications

#### Create a Gmail App Password

1. Go to [myaccount.google.com](https://myaccount.google.com)
2. Security → 2-Step Verification (enable if not already)
3. At the bottom: "App passwords"
4. Create new app password for "Mail"
5. Copy the 16-character password

#### Add GitHub Secrets

1. Go to your repo on GitHub
2. Settings → Secrets and variables → Actions
3. Add these secrets:

| Secret Name | Value |
|-------------|-------|
| `SENDER_EMAIL` | Your Gmail address (e.g., you@gmail.com) |
| `SENDER_PASSWORD` | The 16-character app password |
| `RECIPIENT_EMAIL` | Where to receive alerts (can be same as sender) |

### Step 5: Enable GitHub Actions

1. Go to your repo → Actions tab
2. Click "I understand my workflows, go ahead and enable them"
3. The scraper will now run every 6 hours automatically!

### Step 6: Test It

1. Go to Actions → "MacBook Price Scraper"
2. Click "Run workflow" → "Run workflow"
3. Watch it run and check your email!

## Running Locally

```bash
# Run scraper manually
python cli.py run

# View price history
python cli.py history

# Reconfigure preferences
python cli.py config
```

## Sites Scraped

- Apple Store
- Apple Education Store (student pricing!)
- Best Buy
- Amazon
- Costco
- B&H Photo

## Troubleshooting

### "Email not configured"
Make sure you've added all 3 GitHub secrets correctly.

### "No results found"
- The M5 MacBooks might not be released yet
- Try adjusting your search preferences
- Some sites may block automated requests

### GitHub Actions not running
- Make sure the repository is **public**
- Check that Actions are enabled in Settings → Actions

## Cost

**$0** - Everything is free:
- GitHub Actions: Free for public repos
- Gmail: Free
- No servers needed!

## Customization

Edit `config.json` to:
- Change which sites to scrape
- Adjust price drop alert threshold
- Modify preferences

The scraper runs every 6 hours. To change frequency, edit `.github/workflows/scrape.yml` and modify the cron schedule.
