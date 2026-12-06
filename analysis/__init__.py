from analysis.clustering import ClaimClusterer
from analysis.metrics import MetricsAnalyzer
from analysis.propagation import SourceTracer
from analysis.similarity import (
    compute_similarity_matrix,
    compute_text_similarity,
    compute_tfidf_matrix,
    cosine_similarity,
    normalize_claim_text,
)

__all__ = [
    "ClaimClusterer",
    "MetricsAnalyzer",
    "SourceTracer",
    "compute_similarity_matrix",
    "compute_text_similarity",
    "compute_tfidf_matrix",
    "cosine_similarity",
    "normalize_claim_text",
]
