import re
from dataclasses import dataclass
from pathlib import Path
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

@dataclass
class PolicyChunk:
    doc_id: str
    section: str
    text: str

def load_policy_chunks(policy_dir: Path) -> list[PolicyChunk]:
    """Split each Markdown policy by its top-level numbered sections."""
    chunks: list[PolicyChunk] = []

    for path in sorted(policy_dir.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        matches = list(re.finditer(r"(?m)^## (\d+)\. .*?$", content))

        for i, match in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
            section_text = content[match.start():end].strip()
            chunks.append(PolicyChunk(path.stem, match.group(1), section_text))

    if not chunks:
        raise RuntimeError(f"No policy sections found in {policy_dir}")

    return chunks

class PolicyRetriever:
    def __init__(self, policy_dir: Path):
        self.chunks = load_policy_chunks(policy_dir)
        self.encoder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        vectors = self.encoder.encode(
            [c.text for c in self.chunks],
            normalize_embeddings=True,
            convert_to_numpy=True
        ).astype("float32")
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

    def search(self, question: str, top_k: int = 6):
        query = self.encoder.encode(
            [question], normalize_embeddings=True, convert_to_numpy=True
        ).astype("float32")
        scores, indices = self.index.search(query, min(top_k, len(self.chunks)))
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0:
                results.append((float(score), self.chunks[int(idx)]))
        return results
