import os
import sys
import csv
from pathlib import Path
from datetime import datetime, timezone

import boto3
import gspread

from dotenv import load_dotenv
from google.oauth2.service_account import Credentials

PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.append(str(PROJECT_ROOT))

from google_sheets_config import GOOGLE_SHEETS


# Load environment variables from the project .env file
load_dotenv(PROJECT_ROOT / ".env")


# Google service account credentials
CREDENTIALS_FILE = (
    PROJECT_ROOT /
    "google_credentials/cde-capstone-data-ingestion-c17a5e2d7e34.json"
)

# Read-only Google Sheets permission
SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]

# Local folder for extracted data
OUTPUT_DIR = PROJECT_ROOT / "data/google_sheets"


def connect_to_google_sheets():
    credentials = Credentials.from_service_account_file(
        CREDENTIALS_FILE,
        scopes=SCOPES
    )

    return gspread.authorize(credentials)


def connect_to_s3():
    session = boto3.Session(
        profile_name=os.getenv("AWS_PROFILE"),
        region_name=os.getenv("AWS_REGION")
    )

    return session.client("s3")


def extract_and_upload(client, s3):
    bucket = os.getenv("S3_BUCKET_NAME")

    if not bucket:
        raise ValueError("S3_BUCKET_NAME is missing from .env")

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    for sheet_name, sheet_id in GOOGLE_SHEETS.items():

        print(f"\nExtracting: {sheet_name}")

        spreadsheet = client.open_by_key(sheet_id)
        worksheet = spreadsheet.sheet1

        records = worksheet.get_all_values()

        if not records:
            print("Worksheet is empty. Skipping.")
            continue

        # Create local output folder
        output_folder = (
            OUTPUT_DIR /
            f"source=google_sheets/{sheet_name}"
        )

        output_folder.mkdir(parents=True, exist_ok=True)

        # Create local CSV file
        output_file = output_folder / f"ingestion_date={run_id}.csv"

        with open(
            output_file,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            writer = csv.writer(file)
            writer.writerows(records)

        row_count = len(records) - 1

        # Define destination path in S3
        s3_key = (
            f"raw/source=google_sheets/"
            f"{sheet_name}/"
            f"ingestion_date={run_id}/"
            f"{sheet_name}.csv"
        )

        # Upload CSV file to S3
        s3.upload_file(
            str(output_file),
            bucket,
            s3_key
        )

        print(f"Rows extracted: {row_count}")
        print(f"Local file: {output_file}")
        print(f"Uploaded to: s3://{bucket}/{s3_key}")


if __name__ == "__main__":

    google_client = connect_to_google_sheets()
    s3_client = connect_to_s3()

    print("Successfully connected to Google Sheets!")
    print("Successfully connected to Amazon S3!")

    extract_and_upload(google_client, s3_client)

    print("\nGoogle Sheets extraction and S3 upload completed!")
