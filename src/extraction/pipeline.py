import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from loguru import logger
from src.ingestion.textract_extractor import TextractExtractor
from src.extraction.classifier import DocumentClassifier
from src.extraction.field_extractor import FieldExtractor


class DocumentPipeline:
    def __init__(self):
        self.ocr = TextractExtractor()
        self.classifier = DocumentClassifier()
        self.extractor = FieldExtractor()

    def process(self, s3_key: str) -> dict:
        logger.info(f"Processing {s3_key}...")

        # Step 1: OCR
        ocr_result = self.ocr.extract_text_sync(s3_key)
        raw_text = ocr_result["raw_text"]

        # Step 2: Classify
        classification = self.classifier.classify(raw_text)
        doc_type = classification["predicted_type"]
        logger.info(f"  Classified as: {doc_type} ({classification['confidence']*100:.1f}%)")

        # Step 3: Extract fields
        fields = self.extractor.extract(raw_text, doc_type)
        logger.success(f"  Extracted {sum(1 for v in fields.values() if v)} / {len(fields)} fields")

        # Step 4: Validate
        from src.validation.validator import DocumentValidator
        validator = DocumentValidator()
        validation = validator.validate(fields, doc_type, raw_text)
        logger.info(f"  Validation score: {validation['score']*100:.0f}%")

        return {
            "s3_key": s3_key,
            "document_type": doc_type,
            "classification_confidence": classification["confidence"],
            "extracted_fields": fields,
            "validation": validation,
            "raw_text": raw_text,
        }


if __name__ == "__main__":
    pipeline = DocumentPipeline()
    result = pipeline.process("documents/invoice.pdf")

    print("\n=== PIPELINE RESULT ===")
    print(f"Type: {result['document_type']}")
    print(f"Confidence: {result['classification_confidence']}")
    print("Fields:")
    for k, v in result["extracted_fields"].items():
        print(f"  {k}: {v}")