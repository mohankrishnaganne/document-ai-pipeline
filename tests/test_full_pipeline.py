import sys
import os
import time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loguru import logger
from src.ingestion.textract_extractor import TextractExtractor
from src.extraction.classifier import DocumentClassifier
from src.extraction.field_extractor import FieldExtractor
from src.validation.validator import DocumentValidator
from src.storage.writer import DocumentWriter


def run_pipeline(s3_key: str) -> dict:
    start = time.time()

    ocr = TextractExtractor()
    ocr_result = ocr.extract_text_sync(s3_key)
    raw_text = ocr_result["raw_text"]

    classifier = DocumentClassifier()
    classification = classifier.classify(raw_text)
    doc_type = classification["predicted_type"]

    extractor = FieldExtractor()
    fields = extractor.extract(raw_text, doc_type)

    validator = DocumentValidator()
    validation = validator.validate(fields, doc_type, raw_text)

    elapsed = round(time.time() - start, 2)

    return {
        "s3_key": s3_key,
        "document_type": doc_type,
        "classification_confidence": classification["confidence"],
        "extracted_fields": fields,
        "validation": validation,
        "raw_text": raw_text,
        "latency_seconds": elapsed,
    }


if __name__ == "__main__":
    docs = [
        "documents/invoice.pdf",
        "documents/contract.pdf",
        "documents/sample_id.png",
    ]

    writer = DocumentWriter()
    print("\n=== FULL PIPELINE TEST ===\n")

    total_fields = 0
    total_possible = 0
    total_passed = 0
    total_checks = 0
    latencies = []

    for s3_key in docs:
        result = run_pipeline(s3_key)

        fields_extracted = sum(1 for v in result["extracted_fields"].values() if v)
        fields_total = len(result["extracted_fields"])
        total_fields += fields_extracted
        total_possible += fields_total
        total_passed += result["validation"]["passed"]
        total_checks += result["validation"]["total_checks"]
        latencies.append(result["latency_seconds"])

        try:
            doc_id = writer.save(result)
            db_status = f"saved as document_id={doc_id}"
        except Exception:
            db_status = "DB unavailable (local only)"

        print(f"Document  : {s3_key}")
        print(f"Type      : {result['document_type']} ({result['classification_confidence']*100:.1f}% confidence)")
        print(f"Fields    : {fields_extracted}/{fields_total} extracted")
        print(f"Validation: {result['validation']['score']*100:.0f}% ({result['validation']['passed']}P / {result['validation']['failed']}F)")
        print(f"Latency   : {result['latency_seconds']}s")
        print(f"DB        : {db_status}")
        print("-" * 55)

    writer.close()

    print("\n=== AGGREGATE METRICS ===")
    print(f"Documents processed : 3")
    print(f"Total fields        : {total_fields}/{total_possible} ({total_fields/total_possible*100:.0f}%)")
    print(f"Validation checks   : {total_passed}/{total_checks} passed ({total_passed/total_checks*100:.0f}%)")
    print(f"Avg latency         : {sum(latencies)/len(latencies):.2f}s")
    print(f"Min latency         : {min(latencies):.2f}s")
    print(f"Max latency         : {max(latencies):.2f}s")
    print(f"\n*** SAVE THESE NUMBERS FOR YOUR RESUME BULLETS ***")