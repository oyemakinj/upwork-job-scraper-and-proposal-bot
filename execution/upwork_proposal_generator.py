#!/usr/bin/env python3
"""
Upwork Proposal Generator using OpenAI GPT-4o mini

Generates personalized cover letters and proposals for Upwork jobs using OpenAI GPT-4o mini.
Creates Google Docs for each proposal and outputs to Google Sheets.

Usage:
    python execution/upwork_proposal_generator.py \\
        --input .tmp/upwork_jobs.json \\
        --workers 5 \\
        -o .tmp/upwork_proposals.json
"""

import argparse
import json
import os
import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any, Optional, Tuple

import openai
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


# Load environment variables
load_dotenv()

# Google OAuth scopes
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/documents'
]


class GoogleServicesClient:
    """Client for Google Sheets, Docs, and Drive APIs."""
    
    def __init__(self, credentials_path: str = "credentials.json", token_path: str = "token.json"):
        """Initialize Google API clients."""
        self.creds = self._get_credentials(credentials_path, token_path)
        self.sheets_service = build('sheets', 'v4', credentials=self.creds)
        self.docs_service = build('docs', 'v1', credentials=self.creds)
        self.drive_service = build('drive', 'v3', credentials=self.creds)
        
        # Semaphore to serialize Google Docs creation (parallel creates cause SSL errors)
        self.doc_semaphore = threading.Semaphore(1)
    
    def _get_credentials(self, credentials_path: str, token_path: str):
        """Get Google credentials (supports both service account and OAuth)."""
        import json
        from google.oauth2 import service_account
        
        # Check if credentials.json is a service account
        if os.path.exists(credentials_path):
            with open(credentials_path, 'r') as f:
                cred_data = json.load(f)
            
            if cred_data.get('type') == 'service_account':
                print("Using service account credentials...")
                creds = service_account.Credentials.from_service_account_file(
                    credentials_path,
                    scopes=SCOPES
                )
                return creds
        
        # Otherwise use OAuth flow
        creds = None
        
        # Load existing token
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        
        # Refresh or create new credentials
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                print("Refreshing Google OAuth credentials...")
                creds.refresh(Request())
            else:
                if not os.path.exists(credentials_path):
                    raise FileNotFoundError(
                        f"Google OAuth credentials not found at {credentials_path}. "
                        "Please download from Google Cloud Console."
                    )
                print("Starting Google OAuth flow...")
                flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save credentials
            with open(token_path, 'w') as token:
                token.write(creds.to_json())
            print("Google OAuth credentials saved")
        
        return creds
    
    def create_spreadsheet(self, title: str) -> str:
        """
        Create new Google Sheet with headers.
        
        Args:
            title: Sheet title
            
        Returns:
            Spreadsheet ID
        """
        headers = [
            "Title", "URL", "Budget", "Experience", "Skills", "Category",
            "Client Country", "Client Spent", "Client Hires", "Connects",
            "Apply Link", "Cover Letter", "Proposal Doc"
        ]
        
        spreadsheet = {
            'properties': {'title': title},
            'sheets': [{
                'properties': {'title': 'Jobs'},
                'data': [{
                    'startRow': 0,
                    'startColumn': 0,
                    'rowData': [{
                        'values': [{'userEnteredValue': {'stringValue': h}} for h in headers]
                    }]
                }]
            }]
        }
        
        result = self.sheets_service.spreadsheets().create(body=spreadsheet).execute()
        sheet_id = result['spreadsheetId']
        
        print(f"Created new Google Sheet: https://docs.google.com/spreadsheets/d/{sheet_id}")
        
        return sheet_id
    
    def append_row(self, spreadsheet_id: str, values: List[Any]) -> int:
        """
        Append row to Google Sheet.
        
        Args:
            spreadsheet_id: Spreadsheet ID
            values: List of cell values
            
        Returns:
            Row number (1-indexed)
        """
        body = {'values': [values]}
        
        result = self.sheets_service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range='Jobs!A:M',
            valueInputOption='RAW',
            body=body
        ).execute()
        
        # Extract row number from update range (e.g., "Jobs!A2:M2")
        updated_range = result.get('updates', {}).get('updatedRange', '')
        row_num = int(updated_range.split('!A')[1].split(':')[0]) if updated_range else 0
        
        return row_num
    
    def create_document(self, title: str, content: str, max_retries: int = 4) -> Optional[str]:
        """
        Create Google Doc with content and return shareable link.
        
        Uses exponential backoff retry to handle transient failures.
        Serialized with semaphore to prevent SSL errors.
        
        Args:
            title: Document title
            content: Document content
            max_retries: Maximum retry attempts
            
        Returns:
            Shareable link or None if failed after retries
        """
        for attempt in range(max_retries):
            try:
                with self.doc_semaphore:
                    # Create document
                    doc = self.docs_service.documents().create(
                        body={'title': title}
                    ).execute()
                    
                    doc_id = doc['documentId']
                    
                    # Insert content
                    requests = [{
                        'insertText': {
                            'location': {'index': 1},
                            'text': content
                        }
                    }]
                    
                    self.docs_service.documents().batchUpdate(
                        documentId=doc_id,
                        body={'requests': requests}
                    ).execute()
                    
                    # Set sharing permissions to "anyone with link can view"
                    self.drive_service.permissions().create(
                        fileId=doc_id,
                        body={
                            'type': 'anyone',
                            'role': 'reader'
                        }
                    ).execute()
                    
                    doc_url = f"https://docs.google.com/document/d/{doc_id}/edit"
                    
                    return doc_url
            
            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = 1.5 ** (attempt + 1)
                    print(f"Doc creation failed (attempt {attempt + 1}/{max_retries}), retrying in {wait_time:.1f}s: {e}")
                    time.sleep(wait_time)
                else:
                    print(f"Doc creation failed after {max_retries} attempts: {e}")
                    return None
        
        return None


class ProposalGenerator:
    """Generator for Upwork proposals using OpenAI GPT-4o mini."""
    
    def __init__(self, api_key: str, google_client: GoogleServicesClient):
        """Initialize generator with OpenAI API key and Google client."""
        self.client = openai.OpenAI(api_key=api_key)
        self.google_client = google_client
    
    def generate_cover_letter(self, job: Dict[str, Any], proposal_doc_url: str) -> str:
        """
        Generate cover letter using GPT-4o mini.
        
        Format: ~35 words, above the fold, includes proposal doc link.
        
        Args:
            job: Job dictionary
            proposal_doc_url: URL to proposal Google Doc
            
        Returns:
            Cover letter text
        """
        prompt = f"""Generate a short, punchy Upwork cover letter for this job.

Job Title: {job['title']}
Job Description: {job['description'][:500]}...

Requirements:
- EXACTLY this format: "Hi. I work with [2-4 word paraphrase of their need] daily & just built a [2-5 word thing]. Free walkthrough: {proposal_doc_url}"
- Must be ~35 words total (above the fold)
- Casual, confident tone
- No fluff or generic statements
- Include the proposal doc link at the end

Example:
"Hi. I work with AI automation workflows daily & just built a similar system. Free walkthrough: {proposal_doc_url}"

Generate the cover letter now:"""

        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200,
            temperature=0.7
        )
        
        return response.choices[0].message.content.strip()
    
    def generate_proposal(self, job: Dict[str, Any]) -> str:
        """
        Generate detailed proposal using GPT-4o mini.
        
        Format: First-person, conversational, ~300 words.
        
        Args:
            job: Job dictionary
            
        Returns:
            Proposal text
        """
        prompt = f"""Generate a personalized Upwork proposal for this job.

Job Title: {job['title']}
Job Description: {job['description']}
Budget: {job['budget']}
Skills: {', '.join(job['skills'][:10])}

Requirements:
- First-person, conversational tone (like you're talking to a friend)
- ~300 words total
- EXACTLY this structure:

Hey [name if available, otherwise just "Hey."].

I spent ~15 minutes putting this together for you. In short, it's how I would create your [2-4 word paraphrase] end to end.

I've worked with $MM companies like Anthropic (yes—that Anthropic) and I have a lot of experience designing/building similar workflows.

Here's a step-by-step, along with my reasoning at every point:

My proposed approach

[4-6 numbered steps with WHY for each step. Mention specific tools: n8n, Claude API, Zapier, Make, Python, etc.]

What you'll get

[2-3 concrete deliverables]

Timeline

[Realistic estimate, conversational tone]

- Be specific about tools and technologies
- Show expertise without being arrogant
- Focus on their specific problem, not generic capabilities
- Make it feel like you've already thought through their exact use case

Generate the proposal now:"""

        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2000,
            temperature=0.7
        )
        
        return response.choices[0].message.content.strip()
    
    def process_job(
        self,
        job: Dict[str, Any],
        spreadsheet_id: str
    ) -> Dict[str, Any]:
        """
        Process single job: generate proposal, create doc, add to sheet.
        
        Args:
            job: Job dictionary
            spreadsheet_id: Google Sheet ID
            
        Returns:
            Result dictionary with job_id, cover_letter, proposal_doc_url, etc.
        """
        job_id = job['id']
        job_title = job['title']
        
        print(f"Processing job: {job_title[:50]}...")
        
        try:
            # Generate proposal
            proposal_text = self.generate_proposal(job)
            
            # Create Google Doc
            doc_title = f"Proposal: {job_title[:50]}"
            proposal_doc_url = self.google_client.create_document(doc_title, proposal_text)
            
            # Fallback: embed in sheet if doc creation failed
            if not proposal_doc_url:
                proposal_doc_url = f"[FAILED - See proposal text] {proposal_text[:100]}..."
                print(f"  Warning: Doc creation failed, embedding in sheet")
            
            # Generate cover letter with doc link
            cover_letter = self.generate_cover_letter(job, proposal_doc_url)
            
            # Prepare sheet row
            skills_str = ', '.join(job['skills'][:5])
            row_values = [
                job['title'],
                job['url'],
                job['budget'],
                job['experience_level'],
                skills_str,
                job['category'],
                job['client_country'],
                job['client_spent'],
                job['client_hires'],
                job['connects_required'],
                job['apply_url'],
                cover_letter,
                proposal_doc_url if not proposal_doc_url.startswith('[FAILED') else proposal_text
            ]
            
            # Append to sheet
            row_num = self.google_client.append_row(spreadsheet_id, row_values)
            
            print(f"  ✓ Completed (row {row_num})")
            
            return {
                'job_id': job_id,
                'job_title': job_title,
                'cover_letter': cover_letter,
                'proposal_doc_url': proposal_doc_url,
                'proposal_text': proposal_text,
                'sheet_row': row_num,
                'success': True
            }
        
        except Exception as e:
            print(f"  ✗ Failed: {e}")
            return {
                'job_id': job_id,
                'job_title': job_title,
                'error': str(e),
                'success': False
            }
    
    def process_jobs(
        self,
        jobs: List[Dict[str, Any]],
        spreadsheet_id: str,
        workers: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Process multiple jobs in parallel.
        
        Args:
            jobs: List of job dictionaries
            spreadsheet_id: Google Sheet ID
            workers: Number of parallel workers
            
        Returns:
            List of result dictionaries
        """
        results = []
        
        print(f"\nProcessing {len(jobs)} jobs with {workers} workers...")
        
        with ThreadPoolExecutor(max_workers=workers) as executor:
            # Submit all jobs
            futures = {
                executor.submit(self.process_job, job, spreadsheet_id): job
                for job in jobs
            }
            
            # Collect results as they complete
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
        
        # Summary
        successful = sum(1 for r in results if r['success'])
        failed = len(results) - successful
        
        print(f"\n✓ Completed: {successful}/{len(jobs)} jobs")
        if failed > 0:
            print(f"✗ Failed: {failed} jobs")
        
        return results


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate Upwork proposals using OpenAI GPT-4o mini",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate proposals and create new sheet
  python execution/upwork_proposal_generator.py --input .tmp/upwork_jobs.json
  
  # Append to existing sheet
  python execution/upwork_proposal_generator.py --input .tmp/upwork_jobs.json --sheet-id 1a2b3c4d5e6f
  
  # Use 10 parallel workers
  python execution/upwork_proposal_generator.py --input .tmp/upwork_jobs.json --workers 10
        """
    )
    
    parser.add_argument(
        "--input",
        help="Input JSON file from scraper (required unless --manual is used)"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=5,
        help="Number of parallel LLM workers (default: 5)"
    )
    parser.add_argument(
        "--sheet-id",
        help="Existing Google Sheet ID to append to (creates new if omitted)"
    )
    parser.add_argument(
        "-o", "--output",
        default=".tmp/upwork_proposals.json",
        help="Output JSON file path (default: .tmp/upwork_proposals.json)"
    )
    
    # Manual entry arguments
    parser.add_argument(
        "--manual",
        action="store_true",
        help="Enable manual job entry mode"
    )
    parser.add_argument("--title", help="Job title (manual mode)")
    parser.add_argument("--description", help="Job description (manual mode)")
    parser.add_argument("--budget", default="N/A", help="Job budget (manual mode)")
    parser.add_argument("--skills", default="N/A", help="Comma-separated skills (manual mode)")
    parser.add_argument("--url", default="https://www.upwork.com", help="Job URL (manual mode)")
    
    args = parser.parse_args()
    
    # Get API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not found in environment variables")
        print("Please set it in .env file or export it")
        sys.exit(1)
    
    jobs = []
    
    # Handle manual mode
    if args.manual:
        if not args.title or not args.description:
            print("Error: --title and --description are required for manual mode")
            sys.exit(1)
            
        print("Using manual job entry mode...")
        jobs = [{
            "id": f"manual_{int(time.time())}",
            "title": args.title,
            "description": args.description,
            "budget": args.budget,
            "experience_level": "N/A",
            "skills": [s.strip() for s in args.skills.split(',')] if args.skills else [],
            "category": "Manual Entry",
            "client_country": "N/A",
            "client_spent": 0,
            "client_hires": 0,
            "client_payment_verified": False,
            "connects_required": 0,
            "url": args.url,
            "apply_url": args.url,
            "posted_date": time.strftime("%Y-%m-%d")
        }]
        
    # Handle file input mode
    elif args.input:
        if not os.path.exists(args.input):
            print(f"Error: Input file not found: {args.input}")
            sys.exit(1)
        
        with open(args.input, 'r') as f:
            jobs = json.load(f)
            
        if not jobs:
            print("Error: No jobs found in input file")
            sys.exit(1)
            
        print(f"Loaded {len(jobs)} jobs from {args.input}")
        
    else:
        print("Error: Either --input or --manual (with --title and --description) must be provided")
        parser.print_help()
        sys.exit(1)
    
    try:
        # Initialize Google client
        google_client = GoogleServicesClient()
        
        # Get or create spreadsheet
        if args.sheet_id:
            spreadsheet_id = args.sheet_id
            print(f"Using existing sheet: https://docs.google.com/spreadsheets/d/{spreadsheet_id}")
        else:
            spreadsheet_id = google_client.create_spreadsheet("Upwork Jobs & Proposals")
        
        # Initialize generator
        generator = ProposalGenerator(api_key, google_client)
        
        # Process jobs
        results = generator.process_jobs(jobs, spreadsheet_id, workers=args.workers)
        
        # Save results
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\nSaved results to {args.output}")
        print(f"View sheet: https://docs.google.com/spreadsheets/d/{spreadsheet_id}")
    
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
