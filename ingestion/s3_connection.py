import boto3
from botocore.exceptions import ClientError

AWS_PROFILE = "capstone-dev"
AWS_REGION = "eu-central-1"
S3_BUCKET = "developer-bucket-391742238728"


def get_s3_client():
    session = boto3.Session(
        profile_name=AWS_PROFILE,
        region_name=AWS_REGION
    )

    return session.client("s3")


def test_s3_connection():
    try:
        s3 = get_s3_client()
        s3.head_bucket(Bucket=S3_BUCKET)

        print(f"Successfully connected to S3 bucket: {S3_BUCKET}")
        print(f"AWS Region: {AWS_REGION}")

    except ClientError as error:
        print(f"S3 connection failed: {error}")


def upload_to_s3(local_file, s3_key):
    try:
        s3 = get_s3_client()

        s3.upload_file(
            Filename=local_file,
            Bucket=S3_BUCKET,
            Key=s3_key
        )

        print(f"Successfully uploaded {local_file}")
        print(f"S3 location: s3://{S3_BUCKET}/{s3_key}")

    except (ClientError, OSError) as error:
        print(f"Upload failed: {error}")


if __name__ == "__main__":
    test_s3_connection()
