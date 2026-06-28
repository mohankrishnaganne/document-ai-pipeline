# Multimodal Enterprise Document AI & Agent System

An end-to-end document processing pipeline that classifies, extracts, and validates structured data from invoices, identity documents, and contracts using OCR, zero-shot classification, RAG-based validation, and AWS serverless infrastructure.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![AWS](https://img.shields.io/badge/AWS-Lambda%20%7C%20S3%20%7C%20Textract-orange)
![Docker](https://img.shields.io/badge/Docker-ECR-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Storage-lightblue)

---

## Architecture

```
S3 Upload
    │
    ▼
AWS Lambda (Docker/ECR)
    │
    ├── AWS Textract OCR
    │       └── Raw text extraction
    │
    ├── Hugging Face Zero-Shot Classifier
    │       └── Document type: invoice / contract / identity document
    │
    ├── Rule-Based Field Extractor
    │       └── invoice_number, dates, totals, amounts, names
    │
    ├── FAISS RAG Validator
    │       └── 18 domain rules, 384-dim embeddings, semantic retrieval
    │
    └── PostgreSQL Storage
            └── documents, extracted_fields, validation_checks tables
```

---

## Results

| Metric | Value |
|---|---|
| Documents processed | 10+ |
| Invoice field extraction | 7/7 fields (100%) |
| ID document extraction | 4/4 fields (100%) |
| Validation accuracy (invoice) | 100% |
| Validation accuracy (ID) | 100% |
| Avg warm latency | 4.4s per document |
| Min latency | 2.6s |
| FAISS rules indexed | 18 domain rules |
| Embedding dimensions | 384-dim vectors |
| Lambda memory | 1,612MB used / 3,008MB allocated |

---

## Tech Stack

| Layer | Technology |
|---|---|
| OCR | AWS Textract |
| Classification | Hugging Face `cross-encoder/nli-MiniLM2-L6-H768` |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| Vector Search | FAISS (IndexFlatIP, cosine similarity) |
| Storage | PostgreSQL (psycopg2) |
| Cloud | AWS S3, Lambda, ECR |
| Containerization | Docker (linux/amd64) |
| Orchestration | S3 event triggers → Lambda |

---

## Project Structure

```
document-ai-pipeline/
├── src/
│   ├── ingestion/
│   │   ├── s3_uploader.py          # Upload documents to S3
│   │   └── textract_extractor.py   # OCR via AWS Textract
│   ├── extraction/
│   │   ├── classifier.py           # Zero-shot document classification
│   │   ├── field_extractor.py      # Rule-based field extraction
│   │   └── pipeline.py             # Orchestration layer
│   ├── validation/
│   │   ├── rules.py                # Domain validation rules
│   │   ├── faiss_store.py          # FAISS index build + retrieval
│   │   └── validator.py            # RAG-based validation agent
│   └── storage/
│       ├── schema.py               # PostgreSQL table creation
│       ├── writer.py               # DB persistence layer
│       └── lambda_handler.py       # AWS Lambda entry point
├── tests/
│   └── test_full_pipeline.py       # End-to-end pipeline test
├── data/
│   └── samples/                    # Sample documents (gitignored)
├── Dockerfile                      # Lambda container image
├── cache_models.py                 # Pre-cache HF models at build time
├── config.py                       # Centralized config
├── requirements.txt                # Python dependencies
├── run_single.py                   # Process a single document
├── view_documents.py               # View all DB results
└── README.md
```

---

## Setup

### Prerequisites
- Python 3.12+
- AWS account with Textract, S3, Lambda, ECR access
- PostgreSQL (local or RDS)
- Docker Desktop

### 1. Clone and install
```bash
git clone https://github.com/YOUR_USERNAME/document-ai-pipeline.git
cd document-ai-pipeline
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
# Fill in your AWS credentials and DB config
```

### 3. Create database tables
```bash
python src/storage/schema.py
```

### 4. Build FAISS validation index
```bash
python src/validation/faiss_store.py
```

### 5. Upload sample documents to S3
```bash
python src/ingestion/s3_uploader.py
```

### 6. Run the full pipeline
```bash
python tests/test_full_pipeline.py
```

---

## Usage

### Process a single document
```bash
# Upload to S3
aws s3 cp your-document.pdf s3://YOUR-BUCKET/documents/your-document.pdf

# Run pipeline
python run_single.py  # Edit S3_KEY at top of file
```

### View all processed documents
```bash
python view_documents.py
```

### Automatic processing via Lambda
Upload any PDF or image to `s3://YOUR-BUCKET/documents/` and Lambda triggers automatically, processing and storing results within seconds.

---

## Supported Document Types

| Type | Extracted Fields |
|---|---|
| Invoice | invoice_number, invoice_date, due_date, po_number, subtotal, tax, total_due |
| Contract | agreement_number, effective_date, monthly_fee, term_months, governing_law |
| ID Document | name, dob, id_number, expires |

---

## AWS Deployment

### Build and push container
```bash
docker buildx build --platform linux/amd64 --provenance=false \
  --output type=registry,name=YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/document-ai-pipeline:latest .
```

### Deploy Lambda
```bash
aws lambda create-function \
  --function-name document-ai-processor \
  --package-type Image \
  --code ImageUri=YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/document-ai-pipeline:latest \
  --role arn:aws:iam::YOUR_ACCOUNT:role/lambda-document-ai-role \
  --timeout 300 \
  --memory-size 3008
```

---

## Environment Variables

Create a `.env` file based on `.env.example`:

```env
# AWS
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-bucket-name

# Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=document_ai
DB_USER=postgres
DB_PASSWORD=your_password
```

---

## Author

**Mohan Krishna Ganne**
MS Data Science, Wichita State University
[LinkedIn](https://linkedin.com/in/YOUR_PROFILE) | [GitHub](https://github.com/YOUR_USERNAME)
