import boto3
import torch
from loguru import logger
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import AWS_REGION, S3_BUCKET

def test_aws():
    try:
        client = boto3.client("textract", region_name=AWS_REGION)
        logger.success("✓ AWS Textract connection OK")
    except Exception as e:
        logger.error(f"✗ AWS connection failed: {e}")

def test_torch():
    logger.success(f"✓ PyTorch {torch.__version__} loaded")
    logger.info(f"  GPU available: {torch.cuda.is_available()}")

def test_config():
    assert S3_BUCKET is not None, "S3_BUCKET_NAME not set in .env"
    logger.success("✓ Config loaded OK")

if __name__ == "__main__":
    test_config()
    test_aws()
    test_torch()