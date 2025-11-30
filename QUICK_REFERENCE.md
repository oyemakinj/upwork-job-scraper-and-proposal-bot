# Quick Reference Guide

## Setup (One-time)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure API keys
cp .env.example .env
# Edit .env and add:
#   ANTHROPIC_API_KEY=your_key_here
#   APIFY_API_TOKEN=your_token_here

# 3. Set up Google OAuth
python setup_google_oauth.py
# Follow browser prompts to authorize
```

## Daily Usage

### Option 1: Full Pipeline (Scrape + Generate)

```bash
# Step 1: Scrape jobs from last 24 hours
python execution/upwork_apify_scraper.py \
  --limit 50 \
  --days 1 \
  --verified-payment \
  --min-spent 1000 \
  --experience intermediate,expert

# Step 2: Generate proposals
python execution/upwork_proposal_generator.py \
  --input .tmp/upwork_jobs.json \
  --workers 5
```

### Option 2: Test with Sample Data

```bash
# Generate proposals for 3 sample jobs
python execution/upwork_proposal_generator.py \
  --input test_jobs_sample.json \
  --workers 2
```

### Option 3: Append to Existing Sheet

```bash
# Scrape new jobs
python execution/upwork_apify_scraper.py --limit 20 --days 1

# Append to existing sheet
python execution/upwork_proposal_generator.py \
  --input .tmp/upwork_jobs.json \
  --sheet-id YOUR_SHEET_ID_HERE
```

## Common Customizations

### Change Search Query
```bash
python execution/upwork_apify_scraper.py \
  --query "Python automation OR web scraping" \
  --limit 30
```

### Adjust Parallelization
```bash
# More workers = faster but may hit rate limits
python execution/upwork_proposal_generator.py \
  --input .tmp/upwork_jobs.json \
  --workers 10

# Fewer workers = slower but more reliable
python execution/upwork_proposal_generator.py \
  --input .tmp/upwork_jobs.json \
  --workers 2
```

### Filter by Budget
```bash
# Only jobs with clients who spent $5K+
python execution/upwork_apify_scraper.py \
  --min-spent 5000 \
  --verified-payment
```

## Output Files

| File | Description |
|------|-------------|
| `.tmp/upwork_jobs.json` | Scraped jobs (input for generator) |
| `.tmp/upwork_proposals.json` | Generated proposals with metadata |
| Google Sheet | Final output with all jobs and proposals |

## Troubleshooting

### "APIFY_API_TOKEN not found"
→ Add token to `.env` file

### "ANTHROPIC_API_KEY not found"
→ Add API key to `.env` file

### "credentials.json not found"
→ Download from Google Cloud Console

### SSL errors during Doc creation
→ Reduce `--workers` to 2-3

### Rate limiting
→ Reduce `--workers` or add delays

## Performance

- **10 jobs:** ~2 minutes
- **50 jobs:** ~10-15 minutes
- **Bottleneck:** LLM calls (30-60s each)
- **Speedup:** 10x with 5 parallel workers

## File Structure

```
.
├── execution/
│   ├── upwork_apify_scraper.py       # Scraper
│   └── upwork_proposal_generator.py  # Generator
├── directives/
│   └── upwork_scrape_apply.md        # SOP
├── .tmp/
│   ├── upwork_jobs.json              # Scraped jobs
│   └── upwork_proposals.json         # Proposals
├── test_jobs_sample.json             # Sample data
├── setup_google_oauth.py             # OAuth helper
├── requirements.txt                  # Dependencies
├── .env                              # API keys (gitignored)
├── credentials.json                  # Google OAuth (gitignored)
└── token.json                        # Google token (gitignored)
```

## Tips

1. **Start small:** Test with `--limit 5` first
2. **Verify payment:** Always use `--verified-payment` flag
3. **Client spend:** Filter by `--min-spent 1000` for quality clients
4. **Experience:** Use `--experience intermediate,expert` to avoid entry-level
5. **Workers:** Start with 5, reduce if hitting rate limits
6. **Sheet ID:** Save the sheet ID to append future jobs

## Next Steps

1. Run test with sample data
2. Verify Google Sheet output
3. Run small batch (5-10 real jobs)
4. Scale up to 50+ jobs
5. Automate with cron job (optional)
