#!/usr/bin/env python3
"""
Upwork Job Scraper using Apify Actor

Scrapes Upwork jobs matching AI/automation keywords using the upwork-vibe~upwork-job-scraper
Apify actor. Supports post-scrape filtering for budget, experience, verified payment, and
client spend.

Usage:
    python execution/upwork_apify_scraper.py --limit 50 --days 1 --verified-payment \\
        --min-spent 1000 --experience intermediate,expert -o .tmp/upwork_jobs.json
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

import requests
from dotenv import load_dotenv


# Load environment variables
load_dotenv()


class UpworkApifyScraper:
    """Scraper for Upwork jobs using Apify actor."""
    
    ACTOR_ID = "upwork-vibe~upwork-job-scraper"
    BASE_URL = "https://api.apify.com/v2"
    
    def __init__(self, api_token: str):
        """Initialize scraper with Apify API token."""
        self.api_token = api_token
        self.headers = {"Content-Type": "application/json"}
    
    def start_actor_run(
        self,
        search_query: str,
        limit: int = 50,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> str:
        """
        Start Apify actor run and return run ID.
        
        Args:
            search_query: Search query for Upwork jobs
            limit: Maximum number of jobs to fetch
            from_date: Start date in YYYY-MM-DD format
            to_date: End date in YYYY-MM-DD format
            
        Returns:
            Run ID for polling status
        """
        url = f"{self.BASE_URL}/acts/{self.ACTOR_ID}/runs?token={self.api_token}"
        
        payload = {
            "searchQuery": search_query,
            "limit": limit
        }
        
        if from_date:
            payload["fromDate"] = from_date
        if to_date:
            payload["toDate"] = to_date
        
        print(f"Starting Apify actor run with query: {search_query}")
        print(f"Limit: {limit}, From: {from_date}, To: {to_date}")
        
        response = requests.post(url, json=payload, headers=self.headers)
        response.raise_for_status()
        
        run_data = response.json()
        run_id = run_data["data"]["id"]
        print(f"Actor run started: {run_id}")
        
        return run_id
    
    def poll_run_status(self, run_id: str, timeout: int = 300) -> str:
        """
        Poll actor run status until completion or timeout.
        
        Args:
            run_id: Run ID from start_actor_run
            timeout: Timeout in seconds (default: 5 minutes)
            
        Returns:
            Final status: SUCCEEDED or FAILED
        """
        url = f"{self.BASE_URL}/actor-runs/{run_id}?token={self.api_token}"
        start_time = time.time()
        
        print("Polling run status...")
        
        while time.time() - start_time < timeout:
            response = requests.get(url)
            response.raise_for_status()
            
            run_data = response.json()
            status = run_data["data"]["status"]
            
            if status in ["SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"]:
                print(f"Run completed with status: {status}")
                return status
            
            print(f"Status: {status}, waiting...")
            time.sleep(3)
        
        raise TimeoutError(f"Actor run timed out after {timeout} seconds")
    
    def fetch_results(self, run_id: str) -> List[Dict[str, Any]]:
        """
        Fetch results from completed actor run.
        
        Args:
            run_id: Run ID from start_actor_run
            
        Returns:
            List of job dictionaries
        """
        url = f"{self.BASE_URL}/actor-runs/{run_id}/dataset/items?token={self.api_token}"
        
        print("Fetching results from dataset...")
        
        response = requests.get(url)
        response.raise_for_status()
        
        jobs = response.json()
        print(f"Fetched {len(jobs)} jobs from Apify")
        
        return jobs
    
    def normalize_job(self, job: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize job data to consistent format.
        
        Args:
            job: Raw job data from Apify
            
        Returns:
            Normalized job dictionary
        """
        # Extract job ID from URL
        job_url = job.get("url", "")
        job_id = job_url.split("/")[-1] if job_url else ""
        
        # Build apply URL
        apply_url = f"https://www.upwork.com/nx/proposals/job/{job_id}/apply/" if job_id else ""
        
        # Normalize budget
        budget = job.get("budget", "")
        if isinstance(budget, dict):
            budget = budget.get("amount", "")
        
        # Normalize skills
        skills = job.get("skills", [])
        if isinstance(skills, list):
            skills = [s if isinstance(s, str) else s.get("name", "") for s in skills]
        
        return {
            "id": job_id,
            "title": job.get("title", ""),
            "description": job.get("description", ""),
            "budget": str(budget),
            "experience_level": job.get("experienceLevel", ""),
            "skills": skills,
            "category": job.get("category", ""),
            "client_country": job.get("client", {}).get("country", ""),
            "client_spent": job.get("client", {}).get("totalSpent", 0),
            "client_hires": job.get("client", {}).get("totalHires", 0),
            "client_payment_verified": job.get("client", {}).get("paymentVerified", False),
            "connects_required": job.get("connectsRequired", 0),
            "url": job_url,
            "apply_url": apply_url,
            "posted_date": job.get("postedOn", "")
        }
    
    def filter_jobs(
        self,
        jobs: List[Dict[str, Any]],
        verified_payment: bool = False,
        min_spent: int = 0,
        experience_levels: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Post-filter jobs based on criteria.
        
        Args:
            jobs: List of normalized job dictionaries
            verified_payment: Filter for verified payment clients only
            min_spent: Minimum client total spend in USD
            experience_levels: List of acceptable experience levels
            
        Returns:
            Filtered list of jobs
        """
        filtered = jobs
        
        if verified_payment:
            filtered = [j for j in filtered if j.get("client_payment_verified", False)]
            print(f"After verified payment filter: {len(filtered)} jobs")
        
        if min_spent > 0:
            filtered = [j for j in filtered if j.get("client_spent", 0) >= min_spent]
            print(f"After min spent filter (${min_spent}): {len(filtered)} jobs")
        
        if experience_levels:
            exp_set = set(exp.lower() for exp in experience_levels)
            filtered = [
                j for j in filtered 
                if j.get("experience_level", "").lower() in exp_set
            ]
            print(f"After experience filter ({experience_levels}): {len(filtered)} jobs")
        
        return filtered
    
    def scrape(
        self,
        search_query: str = "AI automation OR machine learning OR LLM OR Claude OR GPT",
        limit: int = 50,
        days: int = 1,
        verified_payment: bool = False,
        min_spent: int = 0,
        experience_levels: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute complete scraping workflow.
        
        Args:
            search_query: Search query for Upwork jobs
            limit: Maximum number of jobs to fetch
            days: Jobs posted within last N days
            verified_payment: Filter for verified payment clients only
            min_spent: Minimum client total spend in USD
            experience_levels: List of acceptable experience levels
            
        Returns:
            List of filtered and normalized job dictionaries
        """
        # Calculate date range
        to_date = datetime.now().strftime("%Y-%m-%d")
        from_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
        # Start actor run
        run_id = self.start_actor_run(
            search_query=search_query,
            limit=limit,
            from_date=from_date,
            to_date=to_date
        )
        
        # Poll until completion
        status = self.poll_run_status(run_id)
        
        if status != "SUCCEEDED":
            raise RuntimeError(f"Actor run failed with status: {status}")
        
        # Fetch results
        raw_jobs = self.fetch_results(run_id)
        
        # Normalize jobs
        normalized_jobs = [self.normalize_job(job) for job in raw_jobs]
        
        # Filter jobs
        filtered_jobs = self.filter_jobs(
            normalized_jobs,
            verified_payment=verified_payment,
            min_spent=min_spent,
            experience_levels=experience_levels
        )
        
        print(f"\nFinal result: {len(filtered_jobs)} jobs after all filters")
        
        return filtered_jobs


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Scrape Upwork jobs using Apify actor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape 50 jobs from last 24 hours with verified payment
  python execution/upwork_apify_scraper.py --limit 50 --days 1 --verified-payment
  
  # Filter by client spend and experience level
  python execution/upwork_apify_scraper.py --min-spent 1000 --experience intermediate,expert
  
  # Custom search query
  python execution/upwork_apify_scraper.py --query "Python automation" --limit 20
        """
    )
    
    parser.add_argument(
        "--query",
        default="AI automation OR machine learning OR LLM OR Claude OR GPT",
        help="Search query for Upwork jobs"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Maximum number of jobs to fetch (default: 50)"
    )
    parser.add_argument(
        "--days",
        type=int,
        default=1,
        help="Jobs posted within last N days (default: 1)"
    )
    parser.add_argument(
        "--verified-payment",
        action="store_true",
        help="Filter for verified payment clients only"
    )
    parser.add_argument(
        "--min-spent",
        type=int,
        default=0,
        help="Minimum client total spend in USD (default: 0)"
    )
    parser.add_argument(
        "--experience",
        help="Comma-separated experience levels: entry,intermediate,expert"
    )
    parser.add_argument(
        "-o", "--output",
        default=".tmp/upwork_jobs.json",
        help="Output JSON file path (default: .tmp/upwork_jobs.json)"
    )
    
    args = parser.parse_args()
    
    # Get API token
    api_token = os.getenv("APIFY_API_TOKEN")
    if not api_token:
        print("Error: APIFY_API_TOKEN not found in environment variables")
        print("Please set it in .env file or export it")
        sys.exit(1)
    
    # Parse experience levels
    experience_levels = None
    if args.experience:
        experience_levels = [exp.strip() for exp in args.experience.split(",")]
    
    # Create scraper
    scraper = UpworkApifyScraper(api_token)
    
    try:
        # Scrape jobs
        jobs = scraper.scrape(
            search_query=args.query,
            limit=args.limit,
            days=args.days,
            verified_payment=args.verified_payment,
            min_spent=args.min_spent,
            experience_levels=experience_levels
        )
        
        # Ensure output directory exists
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
        
        # Save to file
        with open(args.output, "w") as f:
            json.dump(jobs, f, indent=2)
        
        print(f"\nSaved {len(jobs)} jobs to {args.output}")
        
        # Print sample
        if jobs:
            print("\nSample job:")
            sample = jobs[0]
            print(f"  Title: {sample['title']}")
            print(f"  Budget: {sample['budget']}")
            print(f"  Experience: {sample['experience_level']}")
            print(f"  Client spent: ${sample['client_spent']}")
            print(f"  Apply URL: {sample['apply_url']}")
    
    except Exception as e:
        print(f"\nError: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
