import re
import numpy as np

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "by", "for", "from",
    "has", "have", "he", "in", "is", "it", "its", "of", "on", "or", "that",
    "the", "their", "they", "this", "to", "was", "were", "will", "with", "would",
    "also", "about", "after", "over", "into", "more", "than", "who", "which",
    "said", "says", "say", "told", "new", "world", "news",
}


def normalize_claim_text(text):
    """Lowercase text, strip URLs and punctuation, while keeping numbers and % tokens."""
    if not text or not isinstance(text, str):
        return ""
    cleaned = text.lower()
    cleaned = re.sub(r"https?://\S+", " ", cleaned)
    # Keep alphanumeric tokens and percentage signs
    cleaned = re.sub(r"[^a-z0-9%\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def tokenize(text):
    """
    Tokenize normalized claim text into meaningful words plus character 4-grams.
    Subword 4-grams help NumPy TF-IDF match morphology and spelling variants
    across outlets (e.g., warship/warships, dropped/dropping, Firehiwot/Frehiwot).
    """
    normalized = normalize_claim_text(text)
    if not normalized:
        return []

    words = []
    for tok in normalized.split():
        if tok in STOPWORDS:
            continue
        if len(tok) == 1 and not tok.isdigit():
            continue
        words.append(tok)

    tokens = list(words)
    for word in words:
        if len(word) >= 4 and not word.isdigit():
            for idx in range(len(word) - 3):
                tokens.append(f"#{word[idx:idx + 4]}")
    return tokens


def compute_tfidf_matrix(texts):
    """
    Build a TF-IDF NumPy matrix of shape (N, V) for a list of texts.
    """
    tokenized_docs = [tokenize(t) for t in texts]
    vocab = {}
    for tokens in tokenized_docs:
        for tok in tokens:
            if tok not in vocab:
                vocab[tok] = len(vocab)

    n_docs = len(tokenized_docs)
    n_vocab = len(vocab)
    if n_docs == 0 or n_vocab == 0:
        return np.zeros((n_docs, 0), dtype=np.float64)

    tf = np.zeros((n_docs, n_vocab), dtype=np.float64)
    for row_idx, tokens in enumerate(tokenized_docs):
        if not tokens:
            continue
        for tok in tokens:
            tf[row_idx, vocab[tok]] += 1.0
        tf[row_idx] /= len(tokens)

    # Smooth IDF: log((1 + N) / (1 + df)) + 1
    df = np.sum(tf > 0, axis=0)
    idf = np.log((1.0 + n_docs) / (1.0 + df)) + 1.0

    tfidf = tf * idf
    return tfidf


def cosine_similarity(vec_a, vec_b):
    """Compute cosine similarity = dot(A, B) / (norm(A) * norm(B)) using NumPy."""
    if vec_a.size == 0 or vec_b.size == 0:
        return 0.0
    norm_a = np.linalg.norm(vec_a)
    norm_b = np.linalg.norm(vec_b)
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / (norm_a * norm_b))


def compute_similarity_matrix(texts):
    """
    Convert texts to TF-IDF vectors and compute the N x N NumPy cosine similarity matrix.
    """
    n_docs = len(texts)
    if n_docs == 0:
        return np.zeros((0, 0), dtype=np.float64)

    tfidf = compute_tfidf_matrix(texts)
    if tfidf.shape[1] == 0:
        return np.zeros((n_docs, n_docs), dtype=np.float64)

    sim_matrix = np.zeros((n_docs, n_docs), dtype=np.float64)
    for i in range(n_docs):
        for j in range(i, n_docs):
            if i == j:
                sim = 1.0 if np.linalg.norm(tfidf[i]) > 0 else 0.0
            else:
                sim = cosine_similarity(tfidf[i], tfidf[j])
            sim_matrix[i, j] = sim
            sim_matrix[j, i] = sim

    return sim_matrix


def compute_text_similarity(text_a, text_b):
    """Compute NumPy cosine similarity between two individual strings."""
    if not text_a or not text_b:
        return 0.0
    matrix = compute_similarity_matrix([text_a, text_b])
    if matrix.shape != (2, 2):
        return 0.0
    return round(float(matrix[0, 1]), 4)
