
import os
import tempfile
from datetime import datetime, timezone

import boto3
import pandas as pd

from dotenv import load_dotenv
from sqlalchemy import create_engine, URL

load_dotenv()

SCHEMA = "cde_capstone_project"

TABLES = [
    "users",
    "restaurants",
    "orders",
    "order_items",
    "payments",
    "couriers"
]

CHUNK_SIZE = 100_000


def get_database_engine():
    url = URL.create(
        "postgresql+psycopg2",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME")
    )

    return create_engine(
        url,
        connect_args={
            "sslmode": os.getenv("DB_SSLMODE", "require")
        }
    )


def extract_to_s3():
    engine = get_database_engine()

    session = boto3.Session(
        profile_name=os.getenv("AWS_PROFILE"),
        region_name=os.getenv("AWS_REGION")
    )

    s3 = session.client("s3")
    bucket = os.getenv("S3_BUCKET_NAME")

    timestamp = datetime.now(timezone.utc)
    run_id = timestamp.strftime("%Y%m%dT%H%M%SZ")

    try:
        for table in TABLES:
            print(f"\nExtracting: {table}")

            query = f'SELECT * FROM "{SCHEMA}"."{table}"'

            with engine.connect() as connection:
                chunks = pd.read_sql_query(
                    query,
                    connection,
                    chunksize=CHUNK_SIZE
                )

                for part, chunk in enumerate(chunks, start=1):
                    chunk["ingested_at"] = pd.Timestamp.now(tz="UTC")

                    s3_key = (
                        f"raw/source=postgresql/"
                        f"schema={SCHEMA}/"
                        f"table={table}/"
                        f"ingestion_date={run_id}/"
                        f"{table}_part_{part:05d}.parquet"
                    )

                    with tempfile.NamedTemporaryFile(
                        suffix=".parquet",
                        delete=False
                    ) as temp:
                        temp_path = temp.name

                    try:
                        chunk.to_parquet(
                            temp_path,
                            engine="pyarrow",
                            index=False
                        )

                        s3.upload_file(
                            temp_path,
                            bucket,
                            s3_key
                        )

                    finally:
                        if os.path.exists(temp_path):
                            os.remove(temp_path)

                    print(
                        f"Uploaded {len(chunk)} records "
                        f"to s3://{bucket}/{s3_key}"
                    )

        print("\nAll six tables extracted successfully!")

    finally:
        engine.dispose()


if __name__ == "__main__":
    extract_to_s3()

