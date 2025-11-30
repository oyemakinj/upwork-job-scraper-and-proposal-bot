# Upwork Job Scraper & Proposal Generator - SOP

## Overview

This directive documents the complete end-to-end pipeline for scraping Upwork jobs matching AI/automation keywords, generating personalized proposals using OpenAI GPT-4o mini, creating Google Docs for each proposal, and outputting everything to a Google Sheet with one-click apply links.

## Inputs

### Required Environment Variables
- `OPENAI_API_KEY` - OpenAI API key (for GPT-4o mini)
- `APIFY_API_TOKEN` - Apify API token (free tier)

### Required Files
- `token.json` - Google OAuth credentials with scopes: spreadsheets, drive, documents
- `credentials.json` - Google OAuth client configuration (for initial setup)

### CLI Parameters

**Scraper (`execution/upwork_apify_scraper.py`):**
- `--limit` - Maximum number of jobs to fetch (default: 50)
- `--days` - Jobs posted within last N days (default: 1)
- `--verified-payment` - Filter for verified payment clients only
- `--min-spent` - Minimum client total spend in USD (default: 0)
- `--experience` - Comma-separated experience levels: entry,intermediate,expert
- `-o, --output` - Output JSON file path (default: `.tmp/upwork_jobs.json`)

**Proposal Generator (`execution/upwork_proposal_generator.py`):**
- `--input` - Input JSON file from scraper (required)
- `--workers` - Number of parallel LLM workers (default: 5)
- `--sheet-id` - Existing Google Sheet ID to append to (optional, creates new if omitted)
- `-o, --output` - Output JSON file path (default: `.tmp/upwork_proposals.json`)

## Execution Tools

### 1. Upwork Scraper

**Apify Actor:** `upwork-vibe~upwork-job-scraper`

**Workflow:**
1. Submit actor run with search query and filters
2. Poll status every 3 seconds (timeout: 5 minutes)
3. Fetch results from dataset
4. Post-filter results (verified payment, budget, experience, client spend)
5. Output to JSON file

**Job URL Formats:**
- Job page: `https://www.upwork.com/jobs/~{id}`
- Apply page: `https://www.upwork.com/nx/proposals/job/~{id}/apply/`

### 2. Proposal Generator

**LLM Configuration:**
**LLM Configuration:**
- Model: `gpt-4o-mini`
- Temperature: 0.7

**Parallelization Strategy:**
- Use `ThreadPoolExecutor` with configurable workers (default: 5)
- Serialize Google Docs creation with `threading.Semaphore(1)`
- Exponential backoff retry: 1.5s, 3s, 6s, 12s

**Cover Letter Format (~35 words, above the fold):**
```
Hi. I work with [2-4 word paraphrase] daily & just built a [2-5 word thing]. Free walkthrough: [DOC_LINK]
```

**Proposal Format (first-person, conversational, ~300 words):**
```
Hey [name if available].

I spent ~15 minutes putting this together for you. In short, it's how I would create your [2-4 word paraphrase] end to end.

I've worked with $MM companies like Anthropic (yes—that Anthropic) and I have a lot of experience designing/building similar workflows.

Here's a step-by-step, along with my reasoning at every point:

My proposed approach

[4-6 numbered steps with WHY for each, mention specific tools: n8n, Claude API, Zapier, Make, etc.]

What you'll get

[2-3 concrete deliverables]

Timeline

[Realistic estimate, conversational]
```

**Google Docs Creation:**
1. Create document with proposal content
2. Set sharing permissions to "anyone with link can view"
3. Return shareable link
4. Fallback: Embed proposal text in sheet if Doc creation fails after retries

**Google Sheets Output:**
- Auto-create new sheet if `--sheet-id` not provided
- Append to existing sheet if `--sheet-id` provided
- Columns: Title, URL, Budget, Experience, Skills, Category, Client Country, Client Spent, Client Hires, Connects, Apply Link, Cover Letter, Proposal Doc

## Output Format

### Scraper Output (`.tmp/upwork_jobs.json`)
```json
[
  {
    "id": "~01234567890abcdef",
    "title": "Build AI automation workflow",
    "description": "Full job description...",
    "budget": "$500-$1000",
    "experience_level": "intermediate",
    "skills": ["Python", "AI", "Automation"],
    "category": "AI Services",
    "client_country": "United States",
    "client_spent": 5000,
    "client_hires": 12,
    "connects_required": 16,
    "url": "https://www.upwork.com/jobs/~01234567890abcdef",
    "apply_url": "https://www.upwork.com/nx/proposals/job/~01234567890abcdef/apply/"
  }
]
```

### Proposal Generator Output (`.tmp/upwork_proposals.json`)
```json
[
  {
    "job_id": "~01234567890abcdef",
    "job_title": "Build AI automation workflow",
    "cover_letter": "Hi. I work with AI automation daily & just built a similar workflow. Free walkthrough: https://docs.google.com/document/d/...",
    "proposal_doc_url": "https://docs.google.com/document/d/...",
    "proposal_text": "Hey.\n\nI spent ~15 minutes...",
    "sheet_row": 2
  }
]
```

### Google Sheet Format

| Title | URL | Budget | Experience | Skills | Category | Client Country | Client Spent | Client Hires | Connects | Apply Link | Cover Letter | Proposal Doc |
|-------|-----|--------|------------|--------|----------|----------------|--------------|--------------|----------|------------|--------------|--------------|
| Build AI automation workflow | [Link] | $500-$1000 | intermediate | Python, AI, Automation | AI Services | United States | $5,000 | 12 | 16 | [Apply] | Hi. I work with... | [Doc] |

## Edge Cases & Learnings

### Apify Actor Constraints
- **Free tier limitations:** Only `limit`, `fromDate`, `toDate` filters supported
- **Post-filtering required:** Budget, experience, verified payment, client spend must be filtered after scraping
- **Polling strategy:** 3-second intervals prevent rate limiting, 5-minute timeout handles stuck runs
- **Dataset pagination:** Results may be paginated for large datasets

### OpenAI API
- **Rate limits:** 5 parallel workers optimal for standard tier, reduce if hitting limits
- **Model:** GPT-4o mini provides a good balance of speed and quality
- **Timeout handling:** Retry on network errors

### Google APIs
- **Docs creation failures:** Parallel creation causes SSL errors, serialize with semaphore
- **Retry strategy:** Exponential backoff (1.5s, 3s, 6s, 12s) handles transient failures
- **Permissions:** Set "anyone with link can view" for shareable links
- **Fallback:** Embed proposal text in sheet if Doc creation fails after all retries
- **Sheet creation:** Auto-create with proper headers if no sheet ID provided

### Performance Benchmarks
- **10 jobs with 5 workers:** ~2 minutes (vs ~20 minutes sequential)
- **GPT-4o mini:** ~2-5 seconds per call
- **Google Doc creation:** 2-5 seconds each (serialized)
- **End-to-end pipeline (50 jobs):** ~10-15 minutes

## Error Handling Patterns

### Apify Scraper
```python
# Poll with timeout
timeout = time.time() + 300  # 5 minutes
while time.time() < timeout:
    status = check_run_status(run_id)
    if status in ['SUCCEEDED', 'FAILED']:
        break
    time.sleep(3)
```

### Proposal Generator
```python
# Parallel LLM calls
with ThreadPoolExecutor(max_workers=workers) as executor:
    futures = [executor.submit(generate_proposal, job) for job in jobs]
    results = [f.result() for f in futures]

# Serialized Docs creation with retry
doc_semaphore = threading.Semaphore(1)
for attempt in range(4):
    try:
        with doc_semaphore:
            doc_url = create_google_doc(proposal)
            break
    except Exception as e:
        if attempt < 3:
            time.sleep(1.5 ** (attempt + 1))
        else:
            # Fallback: embed in sheet
            doc_url = None
```

## Usage Examples

### Basic Usage (scrape last 24 hours, generate proposals)
```bash
# Step 1: Scrape jobs
python execution/upwork_apify_scraper.py \
  --limit 50 --days 1 --verified-payment \
  --min-spent 1000 --experience intermediate,expert \
  -o .tmp/upwork_jobs.json

# Step 2: Generate proposals and create sheet
python execution/upwork_proposal_generator.py \
  --input .tmp/upwork_jobs.json \
  --workers 5 \
  -o .tmp/upwork_proposals.json
```

### Append to Existing Sheet
```bash
python execution/upwork_proposal_generator.py \
  --input .tmp/upwork_jobs.json \
  --sheet-id 1a2b3c4d5e6f7g8h9i0j \
  --workers 5 \
  -o .tmp/upwork_proposals.json
```

### Small Test Batch
```bash
# Test with 5 jobs
python execution/upwork_apify_scraper.py --limit 5 --days 1 -o .tmp/test_jobs.json
python execution/upwork_proposal_generator.py --input .tmp/test_jobs.json --workers 2 -o .tmp/test_proposals.json
```

## Future Enhancements

- **Auto-apply:** Integrate Upwork API for automatic proposal submission
- **Custom prompts:** Allow user-provided prompt templates for proposals
- **Budget optimization:** Analyze historical data to optimize bid amounts
- **A/B testing:** Test different cover letter formats and track response rates
- **Scheduling:** Cron job for daily automated scraping and proposal generation
