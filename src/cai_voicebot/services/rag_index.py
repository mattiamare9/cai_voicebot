import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class RagIndex:
    """TF-IDF retrieval over a list of text chunks.

    Usage:
        index = RagIndex()
        index.fit(chunks)
        results = index.search("carta d'identità", top_k=2)

    To upgrade to semantic search: replace TfidfVectorizer with a
    sentence-transformers encoder and cosine_similarity stays the same.
    For a scraping pipeline: call fit() with chunks loaded from
    data/scraped_chunks.json instead of hardcoded content.
    """

    def __init__(self) -> None:
        self._vectorizer = TfidfVectorizer(analyzer="word", ngram_range=(1, 2))
        self._matrix: np.ndarray | None = None
        self._chunks: list[str] = []

    def fit(self, chunks: list[str]) -> None:
        self._chunks = chunks
        self._matrix = self._vectorizer.fit_transform(chunks)

    def search(self, query: str, top_k: int = 3) -> list[str]:
        if self._matrix is None or not self._chunks:
            return []
        q_vec = self._vectorizer.transform([query])
        scores = cosine_similarity(q_vec, self._matrix)[0]
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [self._chunks[i] for i in top_indices if scores[i] > 0]
