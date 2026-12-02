"""Deterministic Multi-Criteria College Analytical Rubric Evaluator.
Used as an autonomous, explainable fallback and multi-criteria breakdown engine.
Criteria Weights:
- Conceptual Accuracy: 30%
- Content Completeness: 25%
- Technical Vocabulary & Keywords: 20%
- Relevance to Question: 15%
- Presentation & Clarity: 10%
"""

import numpy as np

RUBRIC_WEIGHTS = {
    'conceptual_accuracy': 0.30,
    'completeness': 0.25,
    'technical_vocabulary': 0.20,
    'relevance': 0.15,
    'clarity': 0.10
}

def evaluate_with_rubric(features: dict, max_marks: float = 100.0) -> dict:
    """
    Evaluates 8-D features using the deterministic multi-criteria college rubric.
    Returns:
        dict containing weighted criteria scores, normalized score, scaled score, and rubric feedback.
    """
    # 1. Conceptual Accuracy (Derived from semantic similarity & concept coverage)
    sem_sim = features.get('semantic_similarity', 0.0)
    concept_cov = features.get('concept_coverage', 0.0)
    conceptual_accuracy = round(float(np.clip(sem_sim * 0.65 + concept_cov * 0.35, 0.0, 1.0)), 4)

    # 2. Content Completeness (Derived from completeness score & length factor)
    comp_score = features.get('completeness_score', 0.0)
    len_factor = features.get('length_factor', 0.0)
    completeness = round(float(np.clip(comp_score * 0.60 + len_factor * 0.40, 0.0, 1.0)), 4)

    # 3. Technical Vocabulary & Keywords (Derived from keyword coverage & TF-IDF similarity)
    kw_cov = features.get('keyword_coverage', 0.0)
    tfidf_sim = features.get('tfidf_similarity', 0.0)
    technical_vocab = round(float(np.clip(kw_cov * 0.60 + tfidf_sim * 0.40, 0.0, 1.0)), 4)

    # 4. Relevance to Question (Derived from content relevance)
    relevance = round(float(np.clip(features.get('content_relevance', 0.0), 0.0, 1.0)), 4)

    # 5. Presentation & Clarity (Derived from OCR confidence & coherence)
    clarity = round(float(np.clip(features.get('ocr_confidence', 0.0), 0.0, 1.0)), 4)

    criteria_breakdown = {
        'conceptual_accuracy': {
            'weight': 30,
            'score': round(conceptual_accuracy * 100, 1),
            'weighted_contribution': round(conceptual_accuracy * 30, 2),
            'remarks': 'Understanding of core concepts and principles.'
        },
        'completeness': {
            'weight': 25,
            'score': round(completeness * 100, 1),
            'weighted_contribution': round(completeness * 25, 2),
            'remarks': 'Coverage of all required parts of the question.'
        },
        'technical_vocabulary': {
            'weight': 20,
            'score': round(technical_vocab * 100, 1),
            'weighted_contribution': round(technical_vocab * 20, 2),
            'remarks': 'Use of correct subject keywords and terms.'
        },
        'relevance': {
            'weight': 15,
            'score': round(relevance * 100, 1),
            'weighted_contribution': round(relevance * 15, 2),
            'remarks': 'Answers directly what the question asks.'
        },
        'clarity': {
            'weight': 10,
            'score': round(clarity * 100, 1),
            'weighted_contribution': round(clarity * 10, 2),
            'remarks': 'Clear handwriting, neat layout, and structure.'
        }
    }

    normalized_score = (
        conceptual_accuracy * RUBRIC_WEIGHTS['conceptual_accuracy'] +
        completeness * RUBRIC_WEIGHTS['completeness'] +
        technical_vocab * RUBRIC_WEIGHTS['technical_vocabulary'] +
        relevance * RUBRIC_WEIGHTS['relevance'] +
        clarity * RUBRIC_WEIGHTS['clarity']
    )
    normalized_score = float(np.clip(normalized_score, 0.0, 1.0))
    score_obtained = round(float(normalized_score * max_marks), 2)
    percentage = round(float(normalized_score * 100.0), 2)

    return {
        'normalized_score': round(normalized_score, 4),
        'score_obtained': score_obtained,
        'percentage': percentage,
        'criteria': criteria_breakdown
    }
