import boto3
import hashlib
from botocore.exceptions import ClientError


# AWS configuration
SOURCE_BUCKET = "cde-capstone-project"
DESTINATION_BUCKET = "developer-bucket-391742238728"

SOURCE_PROFILE = "efeoghene_oghenechoven"
DESTINATION_PROFILE = "capstone-dev"

REGION = "eu-central-1"

DATASETS = [
    "app_events",
    "driver_gps_pings"
]


# Create separate AWS sessions
source_session = boto3.Session(
    profile_name=SOURCE_PROFILE,
    region_name=REGION
)

destination_session = boto3.Session(
    profile_name=DESTINATION_PROFILE,
    region_name=REGION
)


# Create S3 clients
source_s3 = source_session.client("s3")
destination_s3 = destination_session.client("s3")


def transfer_dataset(dataset):

    source_prefix = f"cdebite/{dataset}/"
    destination_prefix = f"raw/source=cde_s3/{dataset}/"

    paginator = source_s3.get_paginator("list_objects_v2")

    uploaded = 0
    skipped = 0
    total_bytes = 0

    print(f"\nStarting transfer: {dataset}")

    for page in paginator.paginate(
        Bucket=SOURCE_BUCKET,
        Prefix=source_prefix
    ):

        for obj in page.get("Contents", []):

            source_key = obj["Key"]
            file_size = obj["Size"]

            if not source_key.endswith(".parquet"):
                continue

            relative_key = source_key[len(source_prefix):]
            destination_key = destination_prefix + relative_key

            # Download the source file and calculate its SHA-256 fingerprint
            response = source_s3.get_object(
                Bucket=SOURCE_BUCKET,
                Key=source_key
            )

            source_content = response["Body"].read()
            source_hash = hashlib.sha256(source_content).hexdigest()

            response["Body"].close()

            # Check whether the destination file already exists
            try:
                existing = destination_s3.get_object(
                    Bucket=DESTINATION_BUCKET,
                    Key=destination_key
                )

                destination_content = existing["Body"].read()
                destination_hash = hashlib.sha256(destination_content).hexdigest()

                existing["Body"].close()

                if source_hash == destination_hash:
                    print(f"Identical file already exists, skipping: {relative_key}")
                    skipped += 1
                    continue

                else:
                    raise ValueError(
                        f"Destination file differs from source: {destination_key}. "
                        "Stopping to avoid overwriting existing data."
                    )

            except ClientError as error:
                error_code = error.response["Error"]["Code"]

                if error_code not in ["404", "NoSuchKey", "NotFound"]:
                    raise

            # Upload the source file if it does not already exist
            destination_s3.put_object(
                Bucket=DESTINATION_BUCKET,
                Key=destination_key,
                Body=source_content
            )

            uploaded += 1
            total_bytes += file_size

            print(f"Uploaded: {relative_key}")

            
    print(f"\nCompleted: {dataset}")
    print(f"New files uploaded: {uploaded}")
    print(f"Existing files skipped: {skipped}")
    print(f"New data transferred: {total_bytes:,} bytes")


if __name__ == "__main__":

    print("Starting CDE S3 to Personal S3 transfer")

    for dataset in DATASETS:
        transfer_dataset(dataset)

    print("\nAll dataset transfers completed!")
