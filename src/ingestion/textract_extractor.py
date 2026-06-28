import os
import sys
import boto3
import time
from loguru import logger

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from config import AWS_REGION, S3_BUCKET


class TextractExtractor:
    def __init__(self):
        self.client = boto3.client("textract", region_name=AWS_REGION)
        self.bucket = S3_BUCKET

    def extract_text_sync(self, s3_key: str) -> dict:
        """
        Synchronous extraction - works for single-page images (JPG/PNG)
        and single-page PDFs. Returns raw text + structured blocks.
        """
        response = self.client.detect_document_text(
            Document={"S3Object": {"Bucket": self.bucket, "Name": s3_key}}
        )
        return self._parse_response(response)

    def extract_with_forms(self, s3_key: str) -> dict:
        """
        Uses AnalyzeDocument with FORMS feature - extracts key-value pairs
        (useful for invoices, IDs with labeled fields like 'Name:', 'Date:')
        """
        response = self.client.analyze_document(
            Document={"S3Object": {"Bucket": self.bucket, "Name": s3_key}},
            FeatureTypes=["FORMS", "TABLES"],
        )
        return self._parse_forms_response(response)

    def _parse_response(self, response: dict) -> dict:
        lines = []
        for block in response.get("Blocks", []):
            if block["BlockType"] == "LINE":
                lines.append(block["Text"])

        return {
            "raw_text": "\n".join(lines),
            "line_count": len(lines),
            "blocks": response.get("Blocks", []),
        }

    def _parse_forms_response(self, response: dict) -> dict:
        blocks = response.get("Blocks", [])
        block_map = {b["Id"]: b for b in blocks}
        key_value_pairs = {}

        for block in blocks:
            if block["BlockType"] == "KEY_VALUE_SET" and "KEY" in block.get("EntityTypes", []):
                key_text = self._get_text_from_relationships(block, block_map)
                value_block = self._get_value_block(block, block_map)
                value_text = self._get_text_from_relationships(value_block, block_map) if value_block else ""
                if key_text:
                    key_value_pairs[key_text.strip().rstrip(":")] = value_text.strip()

        return {
            "key_value_pairs": key_value_pairs,
            "raw_blocks": blocks,
        }

    def _get_text_from_relationships(self, block: dict, block_map: dict) -> str:
        if not block:
            return ""
        text = ""
        for rel in block.get("Relationships", []):
            if rel["Type"] == "CHILD":
                for child_id in rel["Ids"]:
                    child = block_map.get(child_id, {})
                    if child.get("BlockType") == "WORD":
                        text += child.get("Text", "") + " "
        return text

    def _get_value_block(self, key_block: dict, block_map: dict) -> dict:
        for rel in key_block.get("Relationships", []):
            if rel["Type"] == "VALUE":
                for value_id in rel["Ids"]:
                    return block_map.get(value_id)
        return None


if __name__ == "__main__":
    extractor = TextractExtractor()

    # Test with one of your uploaded documents
    test_key = "documents/invoice.pdf"  # change to match your actual filename

    logger.info(f"Running OCR on {test_key}...")
    result = extractor.extract_text_sync(test_key)
    logger.success(f"Extracted {result['line_count']} lines")
    print("\n--- RAW TEXT ---")
    print(result["raw_text"][:500])

    logger.info("\nRunning form field extraction...")
    forms_result = extractor.extract_with_forms(test_key)
    print("\n--- KEY-VALUE PAIRS ---")
    for k, v in forms_result["key_value_pairs"].items():
        print(f"{k}: {v}")