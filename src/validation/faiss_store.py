import os
import sys
import faiss
import numpy as np
import pickle
from loguru import logger
from sentence_transformers import SentenceTransformer

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from config import EMBEDDING_MODEL
from src.validation.rules import VALIDATION_RULES


class FAISSRuleStore:
    """
    Embeds validation rules into a FAISS index.
    At query time, retrieves the most semantically relevant rules
    for a given document field or extracted text snippet.
    """

    def __init__(self, index_path: str = None):
        if index_path is None:
            # Works both locally and in Lambda container
            base = os.path.dirname(os.path.abspath(__file__))
            index_path = os.path.join(base, "faiss_rules.index")
        
        self.index_path = index_path
        self.meta_path = index_path.replace(".index", "_meta.pkl")
        self.model = SentenceTransformer(EMBEDDING_MODEL)
        self.index = None
        self.metadata = []

    def build_index(self):
        """Embed all rules and build FAISS index."""
        all_rules = []
        for doc_type, rules in VALIDATION_RULES.items():
            for rule in rules:
                all_rules.append((rule, doc_type))

        texts = [r[0] for r in all_rules]
        self.metadata = all_rules

        logger.info(f"Embedding {len(texts)} validation rules...")
        embeddings = self.model.encode(texts, show_progress_bar=True)
        embeddings = np.array(embeddings).astype("float32")

        # Normalize for cosine similarity
        faiss.normalize_L2(embeddings)

        dim = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dim)  # Inner product = cosine after normalization
        self.index.add(embeddings)

        # Save index and metadata
        faiss.write_index(self.index, self.index_path)
        with open(self.meta_path, "wb") as f:
            pickle.dump(self.metadata, f)

        logger.success(f"FAISS index built: {len(texts)} rules, dim={dim}")

    def load_index(self):
        print(f"Looking for FAISS index at: {self.index_path}")
        if not os.path.exists(self.index_path):
            # List what's actually in the directory
            base = os.path.dirname(self.index_path)
            print(f"Files in {base}: {os.listdir(base) if os.path.exists(base) else 'DIR NOT FOUND'}")
            raise FileNotFoundError("FAISS index not found. Run build_index() first.")
        self.index = faiss.read_index(self.index_path)
        with open(self.meta_path, "rb") as f:
            self.metadata = pickle.load(f)
        logger.info(f"Loaded FAISS index: {self.index.ntotal} rules")

    def retrieve(self, query: str, doc_type: str, top_k: int = 4) -> list:
        """
        Retrieve top_k most relevant rules for a given query text,
        filtered to the document type.
        """
        query_embedding = self.model.encode([query]).astype("float32")
        faiss.normalize_L2(query_embedding)

        scores, indices = self.index.search(query_embedding, self.index.ntotal)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            rule_text, rule_type = self.metadata[idx]
            if rule_type == doc_type:
                results.append({
                    "rule": rule_text,
                    "score": round(float(score), 3),
                    "doc_type": rule_type,
                })
            if len(results) >= top_k:
                break

        return results


if __name__ == "__main__":
    store = FAISSRuleStore()
    store.build_index()

    # Test retrieval
    results = store.retrieve(
        query="total due amount 1230.88",
        doc_type="invoice"
    )
    print("\nTop matching rules for 'total due amount':")
    for r in results:
        print(f"  [{r['score']}] {r['rule']}")