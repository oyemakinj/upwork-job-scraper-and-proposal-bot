#!/usr/bin/env python3
"""
Setup helper for Google OAuth credentials.

This script guides you through setting up Google OAuth credentials for the
Upwork proposal generator.
"""

import os
import sys
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow


SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/documents'
]


def setup_google_oauth():
    """Set up Google OAuth credentials."""
    print("=" * 60)
    print("Google OAuth Setup for Upwork Proposal Generator")
    print("=" * 60)
    print()
    
    # Check for credentials.json
    if not os.path.exists("credentials.json"):
        print("❌ credentials.json not found!")
        print()
        print("Please follow these steps:")
        print()
        print("1. Go to https://console.cloud.google.com/")
        print("2. Create a new project or select existing")
        print("3. Enable these APIs:")
        print("   - Google Sheets API")
        print("   - Google Docs API")
        print("   - Google Drive API")
        print("4. Go to 'Credentials' → 'Create Credentials' → 'OAuth 2.0 Client ID'")
        print("5. Choose 'Desktop app' as application type")
        print("6. Download the credentials JSON file")
        print("7. Save it as 'credentials.json' in this directory")
        print()
        sys.exit(1)
    
    print("✓ Found credentials.json")
    print()
    
    # Check for existing token
    if os.path.exists("token.json"):
        print("✓ Found existing token.json")
        print()
        
        # Try to load and refresh
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
        
        if creds and creds.valid:
            print("✓ Token is valid!")
            print()
            print("You're all set! You can now run:")
            print("  python execution/upwork_proposal_generator.py --input .tmp/upwork_jobs.json")
            return
        
        if creds and creds.expired and creds.refresh_token:
            print("Token expired, refreshing...")
            creds.refresh(Request())
            
            with open("token.json", 'w') as token:
                token.write(creds.to_json())
            
            print("✓ Token refreshed!")
            print()
            print("You're all set! You can now run:")
            print("  python execution/upwork_proposal_generator.py --input .tmp/upwork_jobs.json")
            return
    
    # Run OAuth flow
    print("Starting OAuth flow...")
    print("A browser window will open for you to authorize the app.")
    print()
    
    flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
    creds = flow.run_local_server(port=0)
    
    # Save credentials
    with open("token.json", 'w') as token:
        token.write(creds.to_json())
    
    print()
    print("✓ OAuth setup complete!")
    print("✓ Credentials saved to token.json")
    print()
    print("You're all set! You can now run:")
    print("  python execution/upwork_proposal_generator.py --input .tmp/upwork_jobs.json")


if __name__ == "__main__":
    try:
        setup_google_oauth()
    except KeyboardInterrupt:
        print("\n\nSetup cancelled.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
