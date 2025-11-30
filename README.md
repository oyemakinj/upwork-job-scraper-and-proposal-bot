# Upwork Job Scraper & Proposal Generator

End-to-end pipeline that scrapes Upwork jobs matching AI/automation keywords, generates personalized cover letters and proposals using OpenAI GPT-4o mini, creates Google Docs for each proposal, and outputs everything to a Google Sheet with one-click apply links.

## Architecture

Follows the 3-layer DOE (Directive-Orchestration-Execution) pattern:

1. **Directive** (`directives/upwork_scrape_apply.md`): Complete SOP documenting inputs, execution tools, output format, edge cases, and learnings
2. **Execution scripts** (`execution/`): Deterministic Python scripts that do the actual work
3. **Orchestration**: Read directives, call scripts, handle errors, update directives with learnings

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment Variables

Copy `.env.example` to `.env` and fill in your API keys:

```bash
cp .env.example .env
```

Edit `.env`:
```
OPENAI_API_KEY=your_openai_api_key_here
APIFY_API_TOKEN=your_apify_token_here
```

### 3. Set Up Google OAuth

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable APIs: Google Sheets API, Google Docs API, Google Drive API
4. Create OAuth 2.0 credentials (Desktop app)
5. Download credentials and save as `credentials.json` in project root
6. Run the proposal generator - it will open browser for OAuth flow
7. Credentials will be saved to `token.json` for future use

### 4. Run the Pipeline

```bash
# Step 1: Scrape Upwork jobs
python execution/upwork_apify_scraper.py \
  --limit 50 --days 1 --verified-payment \
  --min-spent 1000 --experience intermediate,expert \
  -o .tmp/upwork_jobs.json

# Step 2: Generate proposals and create Google Sheet
python execution/upwork_proposal_generator.py \
  --input .tmp/upwork_jobs.json \
  --workers 5 \
  -o .tmp/upwork_proposals.json
```

The script will output a Google Sheets URL with all jobs and proposals.

## Components

### 1. Upwork Scraper (`execution/upwork_apify_scraper.py`)

Scrapes Upwork jobs using the `upwork-vibe~upwork-job-scraper` Apify actor (free tier).

**Features:**
- Search by keywords (default: AI/automation/LLM)
- Filter by date range (e.g., last 24 hours)
- Post-scrape filtering: verified payment, client spend, experience level
- Outputs job data with apply URLs

**CLI Options:**
```bash
--query "AI automation OR machine learning"  # Search query
--limit 50                                   # Max jobs to fetch
--days 1                                     # Jobs from last N days
--verified-payment                           # Filter verified clients
--min-spent 1000                            # Min client spend ($)
--experience intermediate,expert             # Experience levels
-o .tmp/upwork_jobs.json                    # Output file
```

### 2. Proposal Generator (`execution/upwork_proposal_generator.py`)

Generates personalized proposals using OpenAI GPT-4o mini.

**Features:**
- Parallel LLM calls (configurable workers, default: 5)
- Cover letters: ~35 words, includes Google Doc link
- Proposals: ~300 words, first-person, conversational, step-by-step approach
- Google Docs creation with retry logic and fallback
- Google Sheets output with all job details and apply links

**CLI Options:**
```bash
--input .tmp/upwork_jobs.json               # Input from scraper
--workers 5                                  # Parallel LLM workers
--sheet-id 1a2b3c4d5e6f                     # Existing sheet (optional)
-o .tmp/upwork_proposals.json               # Output file
```

**Cover Letter Format:**
```
Hi. I work with [2-4 word paraphrase] daily & just built a [2-5 word thing]. 
Free walkthrough: [DOC_LINK]
```

**Proposal Format:**
```
Hey [name].

I spent ~15 minutes putting this together for you. In short, it's how I would 
create your [2-4 word paraphrase] end to end.

I've worked with $MM companies like Anthropic (yes—that Anthropic) and I have 
a lot of experience designing/building similar workflows.

Here's a step-by-step, along with my reasoning at every point:

My proposed approach
[4-6 numbered steps with WHY for each, specific tools mentioned]

What you'll get
[2-3 concrete deliverables]

Timeline
[Realistic estimate, conversational]
```

## Google Sheet Output

The generated sheet includes these columns:

| Column | Description |
|--------|-------------|
| Title | Job title |
| URL | Job page URL |
| Budget | Project budget |
| Experience | Required experience level |
| Skills | Required skills (top 5) |
| Category | Job category |
| Client Country | Client's country |
| Client Spent | Total client spend ($) |
| Client Hires | Total client hires |
| Connects | Connects required to apply |
| Apply Link | One-click apply URL |
| Cover Letter | Generated cover letter (~35 words) |
| Proposal Doc | Link to Google Doc with full proposal |

## Performance

- **10 jobs with 5 workers:** ~2 minutes (vs ~20 minutes sequential)
- **GPT-4o mini:** ~2-5 seconds per call
- **Google Doc creation:** 2-5 seconds each (serialized)
- **End-to-end pipeline (50 jobs):** ~10-15 minutes

## Error Handling

The pipeline includes robust error handling:

- **Apify:** 3-second polling intervals, 5-minute timeout
- **OpenAI:** Parallel processing with configurable workers
- **Google Docs:** Serialized creation with exponential backoff retry (1.5s, 3s, 6s, 12s)
- **Fallback:** Embeds proposal text in sheet if Doc creation fails

## Troubleshooting

### "APIFY_API_TOKEN not found"
Set your Apify token in `.env` file.

### "OPENAI_API_KEY not found"
Set your OpenAI API key in `.env` file.

### "Google OAuth credentials not found"
Download `credentials.json` from Google Cloud Console.

### SSL errors during Doc creation
The script serializes Doc creation with a semaphore to prevent this. If it still occurs, reduce `--workers`.

### Rate limiting
Reduce `--workers` (try 2-3 instead of 5).

## Directory Structure

```
.
├── directives/
│   └── upwork_scrape_apply.md    # Complete SOP
├── execution/
│   ├── upwork_apify_scraper.py   # Scraper script
│   └── upwork_proposal_generator.py  # Proposal generator
├── .tmp/                          # Temporary files (gitignored)
│   ├── upwork_jobs.json          # Scraped jobs
│   └── upwork_proposals.json     # Generated proposals
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment template
├── .env                          # Your API keys (gitignored)
├── credentials.json              # Google OAuth (gitignored)
├── token.json                    # Google token (gitignored)
└── README.md                     # This file
```

### Manual Job Entry (Helper Script)
To quickly add a job to the main Google Sheet (`13NRX0F1rkXgT6z2VfN7tvzGbZmN8v0KuoLGJFCBsslQ`), use the helper script:

```bash
./add_manual_job.sh "Job Title" "Job Description" "$500" "Python, AI"
```

Arguments:
1. Title (required)
2. Description (required)
3. Budget (optional, default: N/A)
4. Skills (optional, default: N/A)
5. URL (optional, default: https://www.upwork.com)

## Future Enhancements

- Auto-apply via Upwork API
- Custom prompt templates
- Budget optimization based on historical data
- A/B testing for cover letter formats
- Scheduled cron jobs for daily automation

## License

MIT
