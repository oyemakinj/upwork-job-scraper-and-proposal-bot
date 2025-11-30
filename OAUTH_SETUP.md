# Google OAuth Setup Instructions

To enable the Upwork Proposal Generator to create Google Sheets and Docs, you need to set up Google OAuth credentials.

## Steps

### 1. Create Project & Enable APIs
1. Go to [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (e.g., "Upwork Scraper").
3. Go to **APIs & Services** > **Library**.
4. Search for and **ENABLE** the following APIs:
   - **Google Sheets API**
   - **Google Docs API**
   - **Google Drive API**

### 2. Configure Consent Screen
1. Go to **APIs & Services** > **OAuth consent screen**.
2. Select **External** and click **CREATE**.
3. Fill in required fields:
   - App name: "Upwork Scraper"
   - User support email: Your email
   - Developer contact information: Your email
4. Click **SAVE AND CONTINUE**.
5. Skip "Scopes" (click **SAVE AND CONTINUE**).
6. Under "Test users", click **ADD USERS** and add your own email address.
7. Click **SAVE AND CONTINUE**.

### 3. Create Credentials
1. Go to **APIs & Services** > **Credentials**.
2. Click **+ CREATE CREDENTIALS** > **OAuth client ID**.
3. Application type: **Desktop app**.
4. Name: "Upwork Scraper Desktop".
5. Click **CREATE**.
6. Download the JSON file (click the download icon).
7. **Rename** the file to `credentials.json`.
8. **Move** it to this folder: `/Users/new/Documents/Upwork scraper/credentials.json`.

### 4. Authenticate
Run the setup script to generate the token:
```bash
python3 setup_google_oauth.py
```
This will open your browser. Log in with the account you added as a test user and allow the permissions.

