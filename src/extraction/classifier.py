import sys
import os
from transformers import pipeline
from loguru import logger

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class DocumentClassifier:
    """
    Zero-shot document classifier using Hugging Face's BART-MNLI model.
    No training data needed - just define candidate labels.
    """

    def __init__(self):
        logger.info("Loading zero-shot classification model...")
        self.classifier = pipeline(
            "zero-shot-classification",
            model="cross-encoder/nli-MiniLM2-L6-H768"  # ~90MB vs 1.6GB
        )
        self.labels = ["invoice", "contract", "identity document", "receipt"]

    def classify(self, text: str) -> dict:
        # Truncate to avoid token limit issues - first 512 chars is usually enough signal
        snippet = text[:1000]
        result = self.classifier(snippet, self.labels)

        return {
            "predicted_type": result["labels"][0],
            "confidence": round(result["scores"][0], 3),
            "all_scores": dict(zip(result["labels"], [round(s, 3) for s in result["scores"]])),
        }


if __name__ == "__main__":
    classifier = DocumentClassifier()

    sample_text = """
    INVOICE
    Invoice Number: INV-2024-00187
    Invoice Date: 03/14/2024
    Bill To: Northfield Manufacturing LLC
    Total Due: $1,230.88
    """

    result = classifier.classify(sample_text)
    logger.success(f"Predicted: {result['predicted_type']} ({result['confidence']*100:.1f}% confidence)")
    print(result["all_scores"])