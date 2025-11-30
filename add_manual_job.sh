#!/bin/bash

# specific Google Sheet ID
SHEET_ID="13NRX0F1rkXgT6z2VfN7tvzGbZmN8v0KuoLGJFCBsslQ"

# Check if arguments are provided
if [ $# -eq 0 ]; then
    echo "Usage: ./add_manual_job.sh \"Job Title\" \"Job Description\" [Budget] [Skills] [URL]"
    echo "Example: ./add_manual_job.sh \"Python Dev\" \"Need a script...\" \"\$500\" \"Python, API\""
    exit 1
fi

TITLE="$1"
DESCRIPTION="$2"
BUDGET="${3:-N/A}"
SKILLS="${4:-N/A}"
URL="${5:-https://www.upwork.com}"

echo "Adding job to Sheet ID: $SHEET_ID"
echo "Title: $TITLE"

python3 execution/upwork_proposal_generator.py \
    --manual \
    --sheet-id "$SHEET_ID" \
    --title "$TITLE" \
    --description "$DESCRIPTION" \
    --budget "$BUDGET" \
    --skills "$SKILLS" \
    --url "$URL"
