import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import psycopg2
from loguru import logger
from config import DB_CONFIG


class DocumentWriter:
    def __init__(self):
        self.conn = psycopg2.connect(**DB_CONFIG)

    def save(self, pipeline_result: dict) -> int:
        """
        Persist a full pipeline result to PostgreSQL.
        Returns the document_id of the inserted record.
        """
        cur = self.conn.cursor()

        validation = pipeline_result.get("validation", {})

        # Insert main document record
        cur.execute("""
            INSERT INTO documents
                (s3_key, document_type, classification_confidence,
                 validation_score, checks_passed, checks_failed, raw_text)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id;
        """, (
            pipeline_result["s3_key"],
            pipeline_result["document_type"],
            pipeline_result["classification_confidence"],
            validation.get("score"),
            validation.get("passed"),
            validation.get("failed"),
            pipeline_result.get("raw_text", "")[:5000],  # cap at 5KB
        ))

        document_id = cur.fetchone()[0]

        # Insert extracted fields
        for field_name, field_value in pipeline_result.get("extracted_fields", {}).items():
            cur.execute("""
                INSERT INTO extracted_fields (document_id, field_name, field_value)
                VALUES (%s, %s, %s);
            """, (document_id, field_name, str(field_value) if field_value else None))

        # Insert validation checks
        for check in validation.get("details", []):
            cur.execute("""
                INSERT INTO validation_checks (document_id, rule_name, status, message)
                VALUES (%s, %s, %s, %s);
            """, (document_id, check["rule"], check["status"], check["message"]))

        self.conn.commit()
        cur.close()
        logger.success(f"Saved document_id={document_id} to PostgreSQL")
        return document_id

    def get_summary(self) -> list:
        """Pull a summary of all processed documents."""
        cur = self.conn.cursor()
        cur.execute("""
            SELECT id, s3_key, document_type,
                   classification_confidence, validation_score,
                   checks_passed, checks_failed, processed_at
            FROM documents
            ORDER BY processed_at DESC;
        """)
        rows = cur.fetchall()
        cur.close()
        return rows

    def close(self):
        self.conn.close()


if __name__ == "__main__":
    # Test with a mock pipeline result
    writer = DocumentWriter()

    mock_result = {
        "s3_key": "documents/invoice.pdf",
        "document_type": "invoice",
        "classification_confidence": 0.716,
        "extracted_fields": {
            "invoice_number": "INV-2024-00187",
            "invoice_date": "03/14/2024",
            "due_date": "04/13/2024",
            "subtotal": "1,145.00",
            "tax": "85.88",
            "total_due": "1,230.88",
        },
        "validation": {
            "score": 1.0,
            "passed": 5,
            "failed": 0,
            "warnings": 0,
            "details": [
                {"rule": "invoice_number_present", "status": "PASS", "message": "INV-2024-00187"},
                {"rule": "total_math_correct", "status": "PASS", "message": "Math checks out"},
            ]
        },
        "raw_text": "Acme Supply Co. Invoice Number: INV-2024-00187 Total Due: $1,230.88"
    }

    doc_id = writer.save(mock_result)
    print(f"\nInserted as document_id: {doc_id}")

    print("\n=== DOCUMENTS IN DATABASE ===")
    for row in writer.get_summary():
        print(f"  id={row[0]} | {row[2]} | confidence={row[3]} | "
              f"validation={row[4]} | {row[5]}P/{row[6]}F | {row[7]}")

    writer.close()