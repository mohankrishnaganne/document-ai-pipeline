import json
import boto3
import urllib.parse
import os
import sys

sys.path.insert(0, "/var/task")

# Load heavy models at module level - Lambda will cache these between invocations
print("Loading models at module level...")
from src.ingestion.textract_extractor import TextractExtractor
from src.extraction.classifier import DocumentClassifier
from src.extraction.field_extractor import FieldExtractor
from src.validation.validator import DocumentValidator
from src.storage.writer import DocumentWriter

# Initialize once, reuse across invocations
ocr = TextractExtractor()
classifier = DocumentClassifier()
extractor = FieldExtractor()
validator = DocumentValidator()
print("Models loaded successfully")


def handler(event, context):
    try:
        record = event["Records"][0]
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        print(f"Processing: s3://{bucket}/{key}")

        raw_text = ocr.extract_text_sync(key)["raw_text"]
        print(f"OCR complete: {len(raw_text)} chars")

        classification = classifier.classify(raw_text)
        doc_type = classification["predicted_type"]
        print(f"Classified as: {doc_type} ({classification['confidence']*100:.1f}%)")

        fields = extractor.extract(raw_text, doc_type)
        extracted_count = sum(1 for v in fields.values() if v)
        print(f"Extracted {extracted_count}/{len(fields)} fields")

        validation = validator.validate(fields, doc_type, raw_text)
        print(f"Validation score: {validation['score']*100:.0f}%")

        result = {
            "s3_key": key,
            "document_type": doc_type,
            "classification_confidence": classification["confidence"],
            "extracted_fields": fields,
            "validation": validation,
            "raw_text": raw_text,
        }

        try:
            writer = DocumentWriter()
            doc_id = writer.save(result)
            writer.close()
            print(f"Saved as document_id={doc_id}")
        except Exception as db_err:
            print(f"DB unavailable: {db_err}")
            print(f"Pipeline result: doc_type={doc_type}, fields={extracted_count}/{len(fields)}, validation={validation['score']*100:.0f}%")
            doc_id = None

        return {
            "statusCode": 200,
            "body": json.dumps({
                "document_type": doc_type,
                "fields_extracted": extracted_count,
                "validation_score": validation["score"],
                "db_saved": doc_id is not None
            })
        }

    except Exception as e:
        print(f"ERROR: {str(e)}")
        raise