import sys
sys.path.append('.')
from tests.test_full_pipeline import run_pipeline
from src.storage.writer import DocumentWriter

# Change this to any s3 key you want to process
S3_KEY = "documents/your-document.pdf"

result = run_pipeline(S3_KEY)
writer = DocumentWriter()
doc_id = writer.save(result)
writer.close()

print()
print("=== RESULTS ===")
print(f"Type       : {result['document_type']} ({result['classification_confidence']*100:.1f}%)")
print(f"Latency    : {result['latency_seconds']}s")
print(f"Saved as   : document_id={doc_id}")
print()
print("Extracted Fields:")
for k, v in result['extracted_fields'].items():
    print(f"  {k}: {v}")
print()
score = result['validation']['score']
passed = result['validation']['passed']
failed = result['validation']['failed']
print(f"Validation : {score*100:.0f}% ({passed}P / {failed}F)")
for check in result['validation']['details']:
    icon = "V" if check['status'] == "PASS" else "X"
    print(f"  {icon} {check['rule']}: {check['message']}")