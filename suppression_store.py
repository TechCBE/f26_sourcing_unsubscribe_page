import csv
import json
import os
from datetime import datetime, timezone
from functools import lru_cache

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

SUPPRESSION_FILE = os.environ.get("SUPPRESSION_FILE", "suppression_list.csv")

DEFAULT_SHEET_RANGE = "Suppression!A:E"

def sheet_id():
    return os.environ.get("SUPPRESSION_SHEET_ID")

@lru_cache(maxsize = 1)
def sheets_service():
    raw_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")

    if raw_json:
        service_account_info = json.loads(raw_json)
        credentials = Credentials.from_service_account_info(
            service_account_info,
            scopes = SCOPES,
        )
    else:
        raise RuntimeError(
            "Missing Google credentials. Set GOOGLE_SERVICE_ACCOUNT_JSON."
        )

    return build("sheets", "v4", credentials = credentials)

def load_suppressed_emails():
    if sheet_id():
        return load_from_google_sheet()

    return load_from_local_csv()

def append_unsubscribe(email, reason, source, campaign_id):
    row = [
        email.strip().lower(),
        reason,
        source,
        campaign_id or "",
        datetime.now(timezone.utc).isoformat(),
    ]

    if sheet_id():
        append_to_google_sheet(row)
    else:
        append_to_local_csv(row)

def load_from_google_sheet():
    service = sheets_service()

    result = (
        service.spreadsheets()
        .values()
        .get(
            spreadsheetId = sheet_id(),
            range = DEFAULT_SHEET_RANGE,
        )
        .execute()
    )

    rows = result.get("values", [])
    suppressed = set()

    for index, row in enumerate(rows):
        if not row:
            continue

        first_cell = row[0].strip().lower()

        if index == 0 and first_cell == "email":
            continue

        if "@" in first_cell:
            suppressed.add(first_cell)

    return suppressed

def append_to_google_sheet(row):
    service = sheets_service()

    body = {
        "values": [row]
    }

    (
        service.spreadsheets()
        .values()
        .append(
            spreadsheetId = sheet_id(),
            range = DEFAULT_SHEET_RANGE,
            valueInputOption = "USER_ENTERED",
            insertDataOption = "INSERT_ROWS",
            body = body,
        )
        .execute()
    )

def load_from_local_csv():
    if not os.path.exists(SUPPRESSION_FILE):
        return set()

    suppressed = set()

    with open(SUPPRESSION_FILE, "r", newline = "", encoding = "utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            email = row.get("email", "").strip().lower()

            if "@" in email:
                suppressed.add(email)

    return suppressed

def append_to_local_csv(row):
    file_exists = os.path.exists(SUPPRESSION_FILE)

    with open(SUPPRESSION_FILE, "a", newline = "", encoding = "utf-8") as f:
        writer = csv.writer(f)

        if not file_exists:
            writer.writerow([
                "email",
                "reason",
                "source",
                "campaign_id",
                "timestamp_utc",
            ])

        writer.writerow(row)