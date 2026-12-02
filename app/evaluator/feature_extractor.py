import os
import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Global cache for SBERT model
_SBERT_MODEL = None

def get_sbert_model():
    """Load SBERT model from local directory or HuggingFace cache."""
    global _SBERT_MODEL
    if _SBERT_MODEL is not None:
        return _SBERT_MODEL

    try:
        from sentence_transformers import SentenceTransformer
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        local_sbert_path = os.path.join(base_dir, 'models', 'sbert')

        if os.path.exists(local_sbert_path) and os.listdir(local_sbert_path):
            _SBERT_MODEL = SentenceTransformer(local_sbert_path)
        else:
            _SBERT_MODEL = SentenceTransformer('all-MiniLM-L6-v2')
        return _SBERT_MODEL
    except Exception as e:
        print(f"Warning: SBERT model load failed ({e}), using fallback similarity.")
        return None

def extract_keywords(text: str, top_n: int = 15) -> list[str]:
    """Extract top salient domain keywords and phrases from reference text."""
    if not text or len(text.strip()) < 5:
        return []

    # Stopwords list
    stopwords = {
        'the', 'is', 'at', 'which', 'on', 'and', 'a', 'an', 'in', 'to', 'for', 'of',
        'with', 'as', 'by', 'that', 'this', 'it', 'from', 'or', 'are', 'be', 'has',
        'have', 'was', 'were', 'can', 'will', 'been', 'each', 'all', 'any', 'these',
        'those', 'such', 'into', 'both', 'between', 'what', 'how', 'why', 'when'
    }

    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
    filtered_words = [w for w in words if w not in stopwords]

    # Frequency counting
    counts = {}
    for w in filtered_words:
        counts[w] = counts.get(w, 0) + 1

    sorted_words = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    return [w for w, _ in sorted_words[:top_n]]

def extract_concepts(text: str) -> list[str]:
    """Extract multi-word domain concepts or technical terms."""
    # Look for capitalized terms, hyphenated terms, or key patterns
    patterns = re.findall(r'\b[A-Z][a-zA-Z]*(?:\s+[A-Z][a-zA-Z]*)*\b', text)
    cleaned = set([p.strip().lower() for p in patterns if len(p.strip()) > 3])

    # Also capture key technical terms with suffixes (e.g. -ation, -ing, -ity, -ism, -ence)
    tech_terms = re.findall(r'\b\w{4,}(?:ation|ity|ing|ence|ance|ism|ment|oid|ive|logy)\b', text.lower())
    cleaned.update(tech_terms)
    return list(cleaned)

def compute_8d_features(
    student_text: str,
    reference_text: str,
    question_text: str = "",
    ocr_confidence: float = 1.0,
    emb_student=None,
    emb_ref=None,
    emb_context=None
) -> dict:
    """
    Compute the complete 8-Dimensional Feature Vector:
    1. semantic_similarity (SBERT dense embedding cosine similarity)
    2. tfidf_similarity (TF-IDF n-gram vector cosine similarity)
    3. keyword_coverage (Model technical keywords presence ratio)
    4. concept_coverage (Domain concepts & terminology presence)
    5. content_relevance (Relevance to question & domain topic)
    6. completeness_score (Structural and informational depth)
    7. ocr_confidence (Text coherence, valid vocabulary ratio)
    8. length_factor (Calibrated non-linear length scaling)
    """
    student_clean = student_text.strip()
    reference_clean = reference_text.strip()
    question_clean = question_text.strip() if question_text else ""

    if not student_clean:
        return {
            'semantic_similarity': 0.0,
            'tfidf_similarity': 0.0,
            'keyword_coverage': 0.0,
            'concept_coverage': 0.0,
            'content_relevance': 0.0,
            'completeness_score': 0.0,
            'ocr_confidence': 0.0,
            'length_factor': 0.0
        }

    # 1. Semantic Similarity (SBERT 384-D)
    if emb_student is not None and emb_ref is not None:
        try:
            sim = cosine_similarity([emb_student], [emb_ref])[0][0]
            semantic_sim = float(np.clip(sim, 0.0, 1.0))
        except Exception:
            semantic_sim = 0.5
    else:
        model = get_sbert_model()
        if model is not None:
            try:
                embeddings = model.encode([student_clean, reference_clean])
                sim = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
                semantic_sim = float(np.clip(sim, 0.0, 1.0))
            except Exception:
                semantic_sim = 0.5
        else:
            semantic_sim = 0.5

    # 2. TF-IDF Cosine Similarity
    try:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, stop_words='english')
        tfidf_matrix = vectorizer.fit_transform([student_clean, reference_clean])
        tfidf_sim = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
        tfidf_sim = float(np.clip(tfidf_sim, 0.0, 1.0))
    except Exception:
        tfidf_sim = 0.0

    # 3. Dynamic Keyword Coverage
    ref_keywords = extract_keywords(reference_clean, top_n=15)
    if ref_keywords:
        student_lower = student_clean.lower()
        matched_kw = sum(1 for kw in ref_keywords if kw in student_lower)
        keyword_coverage = float(matched_kw / len(ref_keywords))
    else:
        keyword_coverage = 0.5
    keyword_coverage = float(np.clip(keyword_coverage, 0.0, 1.0))

    # 4. Concept Coverage
    ref_concepts = extract_concepts(reference_clean)
    if ref_concepts:
        student_lower = student_clean.lower()
        matched_concepts = sum(1 for c in ref_concepts if c in student_lower)
        concept_coverage = float(matched_concepts / len(ref_concepts))
    else:
        concept_coverage = keyword_coverage
    concept_coverage = float(np.clip(concept_coverage, 0.0, 1.0))

    # 5. Content Relevance
    context_text = f"{question_clean} {reference_clean}".strip()
    if emb_student is not None and emb_context is not None:
        try:
            rel = cosine_similarity([emb_student], [emb_context])[0][0]
            content_relevance = float(np.clip(rel, 0.0, 1.0))
        except Exception:
            content_relevance = (semantic_sim + tfidf_sim) / 2.0
    elif context_text and model is not None:
        try:
            emb_student = model.encode([student_clean])[0]
            emb_context = model.encode([context_text])[0]
            rel = cosine_similarity([emb_student], [emb_context])[0][0]
            content_relevance = float(np.clip(rel, 0.0, 1.0))
        except Exception:
            content_relevance = (semantic_sim + tfidf_sim) / 2.0
    else:
        content_relevance = (semantic_sim + tfidf_sim) / 2.0

    # 6. Completeness Score (Sentences and explanation depth)
    student_sentences = [s for s in re.split(r'[.!?\n]+', student_clean) if len(s.strip()) > 10]
    ref_sentences = [s for s in re.split(r'[.!?\n]+', reference_clean) if len(s.strip()) > 10]
    sent_ratio = len(student_sentences) / max(1, len(ref_sentences))
    completeness_score = float(np.clip(sent_ratio * 0.8 + keyword_coverage * 0.2, 0.0, 1.0))

    # 7. OCR Confidence & Text Coherence
    student_words = re.findall(r'\b[a-zA-Z]+\b', student_clean)
    if student_words:
        valid_words_ratio = sum(1 for w in student_words if len(w) > 2) / len(student_words)
    else:
        valid_words_ratio = 0.0
    coherence = float(np.clip(ocr_confidence * 0.7 + valid_words_ratio * 0.3, 0.0, 1.0))

    # 8. Length Factor (Calibrated non-linear penalty for brevity)
    student_word_count = len(student_clean.split())
    ref_word_count = max(1, len(reference_clean.split()))
    raw_ratio = student_word_count / ref_word_count
    # Cap at 1.0, scale generously up to 80% length
    length_factor = float(np.clip(raw_ratio * 1.25, 0.0, 1.0))

    return {
        'semantic_similarity': round(semantic_sim, 4),
        'tfidf_similarity': round(tfidf_sim, 4),
        'keyword_coverage': round(keyword_coverage, 4),
        'concept_coverage': round(concept_coverage, 4),
        'content_relevance': round(content_relevance, 4),
        'completeness_score': round(completeness_score, 4),
        'ocr_confidence': round(coherence, 4),
        'length_factor': round(length_factor, 4)
    }

def features_dict_to_array(f_dict: dict) -> np.ndarray:
    """Convert 8-D feature dictionary to numpy array for model inference."""
    return np.array([
        f_dict.get('semantic_similarity', 0.0),
        f_dict.get('tfidf_similarity', 0.0),
        f_dict.get('keyword_coverage', 0.0),
        f_dict.get('concept_coverage', 0.0),
        f_dict.get('content_relevance', 0.0),
        f_dict.get('completeness_score', 0.0),
        f_dict.get('ocr_confidence', 0.0),
        f_dict.get('length_factor', 0.0)
    ], dtype=np.float32)
