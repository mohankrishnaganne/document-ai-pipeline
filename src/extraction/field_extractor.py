import re
from loguru import logger


class FieldExtractor:
    """
    Rule-based field extraction tailored to document type.
    Operates on raw OCR text (the LINE output from Textract, not FORMS).
    """

    def extract(self, text: str, doc_type: str) -> dict:
        if doc_type == "invoice":
            return self._extract_invoice_fields(text)
        elif doc_type == "contract":
            return self._extract_contract_fields(text)
        elif doc_type == "identity document":
            return self._extract_id_fields(text)
        else:
            return {"warning": f"No extractor defined for type: {doc_type}"}

    def _extract_invoice_fields(self, text: str) -> dict:
        fields = {}

        patterns = {
        "invoice_number": r"(?:Invoice Number|Invoice number|Invoice #|Invoice No\.?)\s*:?\s*([A-Z0-9\-]+)",
        "invoice_date": r"(?:Invoice Date|Date of issue|Issue Date)\s*:?\s*([\w]+\s+\d{1,2},?\s+\d{4}|[\d/]+)",
        "due_date": r"(?:Due Date|Date due|Payment Due)\s*:?\s*([\w]+\s+\d{1,2},?\s+\d{4}|[\d/]+)",
        "po_number": r"PO Number\s*:?\s*([A-Z0-9\-]+)",
        "subtotal": r"Subtotal\s*:?\s*\$?([\d,]+\.\d{2})",
        "tax": r"(?:Tax|VAT|GST)[^:]*:?\s*\$?([\d,]+\.\d{2})",
        "total_due": r"(?:Total Due|Total|Amount due|Amount Due)\s*:?\s*\$?([\d,]+\.\d{2})",
        }

        for field_name, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            fields[field_name] = match.group(1) if match else None

        return fields

    def _extract_contract_fields(self, text: str) -> dict:
        fields = {}

        patterns = {
            "agreement_number": r"Agreement No\.?\s*([A-Z0-9\-]+)",
            "effective_date": r"Effective Date[^,]*,?\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})",
            "monthly_fee": r"monthly fee of\s*\$?([\d,]+\.\d{2})",
            "term_months": r"period of\s*(twelve|six|three|\d+)\s*\(?\d*\)?\s*months",
            "governing_law": r"laws of the State of\s*([A-Za-z]+)",
        }

        for field_name, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            fields[field_name] = match.group(1) if match else None

        return fields

    def _extract_id_fields(self, text: str) -> dict:
        fields = {}

        patterns = {
            "name": r"NAME\s*\n?\s*([A-Z\s]+)",
            "dob": r"DOB\s*\n?\s*([\d/]+)",
            "id_number": r"ID NUMBER\s*\n?\s*([A-Z0-9\-]+)",
            "expires": r"EXPIRES\s*\n?\s*([\d/]+)",
        }

        for field_name, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            fields[field_name] = match.group(1).strip() if match else None

        return fields


if __name__ == "__main__":
    extractor = FieldExtractor()

    sample_invoice_text = """
    INVOICE
    Invoice Number: INV-2024-00187
    Invoice Date: 03/14/2024
    Due Date: 04/13/2024
    PO Number: PO-55821
    Subtotal: $1,145.00
    Tax (7.5%): $85.88
    Total Due: $1,230.88
    """

    result = extractor.extract(sample_invoice_text, "invoice")
    logger.success("Extracted invoice fields:")
    for k, v in result.items():
        print(f"  {k}: {v}")