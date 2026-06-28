# Validation rules per document type.
# These get embedded into FAISS and retrieved semantically at runtime.

VALIDATION_RULES = {
    "invoice": [
        "Invoice must have a unique invoice number in format INV-YYYY-NNNNN",
        "Invoice date must be present and in MM/DD/YYYY format",
        "Due date must be present and after invoice date",
        "Subtotal must be a positive dollar amount",
        "Tax must be a percentage of subtotal",
        "Total due must equal subtotal plus tax",
        "Vendor name and billing address must be present",
        "Bill-to company name must be present",
    ],
    "contract": [
        "Agreement number must be present",
        "Effective date must be explicitly stated",
        "Monthly fee or compensation amount must be specified",
        "Contract term duration in months must be stated",
        "Governing law jurisdiction must be identified",
        "Termination clause must be present",
    ],
    "identity document": [
        "Full name must be present",
        "Date of birth must be in MM/DD/YYYY format",
        "ID number must be present",
        "Expiration date must be present and in the future",
    ],
}