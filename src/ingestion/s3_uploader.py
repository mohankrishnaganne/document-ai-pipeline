import os
import sys
import boto3
from loguru import logger
from botocore.exceptions import ClientError

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from config import AWS_REGION, S3_BUCKET


class S3Uploader:
    def __init__(self):
        self.client = boto3.client("s3", region_name=AWS_REGION)
        self.bucket = S3_BUCKET

    def upload_file(self, local_path: str, s3_key: str = None) -> str:
        """Upload a local file to S3, return the S3 key."""
        if s3_key is None:
            s3_key = f"documents/{os.path.basename(local_path)}"

        try:
            self.client.upload_file(local_path, self.bucket, s3_key)
            logger.success(f"Uploaded {local_path} -> s3://{self.bucket}/{s3_key}")
            return s3_key
        except ClientError as e:
            logger.error(f"Upload failed: {e}")
            raise

    def list_documents(self, prefix: str = "documents/") -> list:
        """List all documents currently in the bucket."""
        response = self.client.list_objects_v2(Bucket=self.bucket, Prefix=prefix)
        return [obj["Key"] for obj in response.get("Contents", [])]


if __name__ == "__main__":
    uploader = S3Uploader()
    # Quick test - upload all files in data/samples/
    sample_dir = "data/samples"
    for fname in os.listdir(sample_dir):
        local_path = os.path.join(sample_dir, fname)
        if os.path.isfile(local_path):
            uploader.upload_file(local_path)

    logger.info("Current documents in bucket:")
    for key in uploader.list_documents():
        logger.info(f"  - {key}")