from transformers import pipeline
from sentence_transformers import SentenceTransformer

print("Downloading lightweight classifier...")
pipeline("zero-shot-classification", model="cross-encoder/nli-MiniLM2-L6-H768")

print("Downloading embedding model...")
SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

print("Models cached successfully")