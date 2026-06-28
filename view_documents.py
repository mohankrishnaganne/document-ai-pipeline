import sys
sys.path.append('.')
from config import DB_CONFIG
import psycopg2

conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()
cur.execute("""
    SELECT id, s3_key, document_type, validation_score, 
           checks_passed, checks_failed, processed_at 
    FROM documents 
    ORDER BY processed_at DESC
""")

rows = cur.fetchall()
print(f"\nTotal documents in database: {len(rows)}\n")
print(f"{'ID':<5} {'Type':<22} {'Valid':<8} {'P/F':<8} {'File':<45} Processed")
print("-" * 110)
for row in rows:
    doc_id, s3_key, doc_type, val_score, passed, failed, processed_at = row
    val_pct = f"{float(val_score):.0%}" if val_score is not None else "N/A"
    pf = f"{passed}P/{failed}F"
    print(f"{doc_id:<5} {str(doc_type):<22} {val_pct:<8} {pf:<8} {s3_key:<45} {processed_at}")

print()

# Also show latest document's extracted fields
cur.execute("""
    SELECT field_name, field_value 
    FROM extracted_fields 
    WHERE document_id = (SELECT MAX(id) FROM documents)
""")
fields = cur.fetchall()
if fields:
    print("Latest document extracted fields:")
    for field_name, field_value in fields:
        print(f"  {field_name}: {field_value}")

conn.close()