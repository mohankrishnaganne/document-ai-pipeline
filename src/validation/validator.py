import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from loguru import logger
from src.validation.faiss_store import FAISSRuleStore


class DocumentValidator:
    """
    Validates extracted fields against semantically retrieved rules.
    Uses FAISS to find relevant rules, then runs deterministic checks.
    """

    def __init__(self):
        self.store = FAISSRuleStore()
        self.store.load_index()

    def validate(self, extracted_fields: dict, doc_type: str, raw_text: str) -> dict:
        results = []

        if doc_type == "invoice":
            results = self._validate_invoice(extracted_fields, raw_text)
        elif doc_type == "contract":
            results = self._validate_contract(extracted_fields, raw_text)
        elif doc_type == "identity document":
            results = self._validate_id(extracted_fields, raw_text)

        passed = sum(1 for r in results if r["status"] == "PASS")
        failed = sum(1 for r in results if r["status"] == "FAIL")
        warnings = sum(1 for r in results if r["status"] == "WARN")

        return {
            "doc_type": doc_type,
            "total_checks": len(results),
            "passed": passed,
            "failed": failed,
            "warnings": warnings,
            "score": round(passed / len(results), 2) if results else 0,
            "details": results,
        }

    def _check(self, rule_name: str, condition: bool, message: str, warn: bool = False) -> dict:
        if condition:
            return {"rule": rule_name, "status": "PASS", "message": message}
        elif warn:
            return {"rule": rule_name, "status": "WARN", "message": message}
        else:
            return {"rule": rule_name, "status": "FAIL", "message": message}

    def _validate_invoice(self, fields: dict, raw_text: str) -> list:
        results = []

        # Check invoice number
        results.append(self._check(
            "invoice_number_present",
            fields.get("invoice_number") is not None,
            f"Invoice number: {fields.get('invoice_number', 'MISSING')}"
        ))

        # Check dates present
        results.append(self._check(
            "invoice_date_present",
            fields.get("invoice_date") is not None,
            f"Invoice date: {fields.get('invoice_date', 'MISSING')}"
        ))

        results.append(self._check(
            "due_date_present",
            fields.get("due_date") is not None,
            f"Due date: {fields.get('due_date', 'MISSING')}"
        ))

        # Math validation: subtotal + tax = total
        try:
            subtotal = float(fields["subtotal"].replace(",", ""))
            tax = float(fields["tax"].replace(",", ""))
            total = float(fields["total_due"].replace(",", ""))
            expected_total = round(subtotal + tax, 2)
            math_ok = abs(expected_total - total) < 0.02

            results.append(self._check(
                "total_math_correct",
                math_ok,
                f"Subtotal ${subtotal} + Tax ${tax} = ${expected_total} | Stated total: ${total}"
            ))
        except Exception:
            results.append(self._check(
                "total_math_correct", False,
                "Could not validate math — one or more amount fields missing"
            ))

        # Semantic retrieval: log which rules were considered
        relevant_rules = self.store.retrieve("vendor name billing address", "invoice")
        top_rule = relevant_rules[0]["rule"] if relevant_rules else ""
        vendor_present = any(word in raw_text.lower() for word in [
            "inc", "llc", "ltd", "corp", "co.", "company", "group", "services"
        ])
        results.append(self._check(
            "vendor_info_present",
            vendor_present,
            f"Vendor info check (rule: '{top_rule[:60]}...')"
        ))

        return results

    def _validate_contract(self, fields: dict, raw_text: str) -> list:
        results = []

        results.append(self._check(
            "agreement_number_present",
            fields.get("agreement_number") is not None,
            f"Agreement number: {fields.get('agreement_number', 'MISSING')}"
        ))

        results.append(self._check(
            "effective_date_present",
            fields.get("effective_date") is not None,
            f"Effective date: {fields.get('effective_date', 'MISSING')}"
        ))

        results.append(self._check(
            "compensation_present",
            fields.get("monthly_fee") is not None,
            f"Monthly fee: {fields.get('monthly_fee', 'MISSING')}"
        ))

        results.append(self._check(
            "governing_law_present",
            fields.get("governing_law") is not None,
            f"Governing law: {fields.get('governing_law', 'MISSING')}"
        ))

        results.append(self._check(
            "termination_clause_present",
            "terminat" in raw_text.lower(),
            "Termination clause found in document"
        ))

        return results

    def _validate_id(self, fields: dict, raw_text: str) -> list:
        results = []

        results.append(self._check(
            "name_present",
            fields.get("name") is not None,
            f"Name: {fields.get('name', 'MISSING')}"
        ))

        results.append(self._check(
            "dob_present",
            fields.get("dob") is not None,
            f"Date of birth: {fields.get('dob', 'MISSING')}"
        ))

        results.append(self._check(
            "id_number_present",
            fields.get("id_number") is not None,
            f"ID number: {fields.get('id_number', 'MISSING')}"
        ))

        results.append(self._check(
            "expiry_present",
            fields.get("expires") is not None,
            f"Expiry: {fields.get('expires', 'MISSING')}"
        ))

        return results


if __name__ == "__main__":
    validator = DocumentValidator()

    # Simulate invoice output from Phase 3
    test_fields = {
        "invoice_number": "INV-2024-00187",
        "invoice_date": "03/14/2024",
        "due_date": "04/13/2024",
        "po_number": "PO-55821",
        "subtotal": "1,145.00",
        "tax": "85.88",
        "total_due": "1,230.88",
    }

    result = validator.validate(
        extracted_fields=test_fields,
        doc_type="invoice",
        raw_text="Acme Supply Co. 123 Industrial Pkwy Total Due: $1,230.88"
    )

    print(f"\n=== VALIDATION REPORT ===")
    print(f"Score: {result['score']*100:.0f}%  |  "
          f"Passed: {result['passed']}  |  "
          f"Failed: {result['failed']}  |  "
          f"Warnings: {result['warnings']}")
    print("\nChecks:")
    for check in result["details"]:
        icon = "✓" if check["status"] == "PASS" else "✗" if check["status"] == "FAIL" else "⚠"
        print(f"  {icon} [{check['status']}] {check['rule']}: {check['message']}")