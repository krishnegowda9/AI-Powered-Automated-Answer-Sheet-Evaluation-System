import os
import joblib
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

from app.evaluator.feature_extractor import compute_8d_features, features_dict_to_array

def train_evaluator_model():
    base_dir = os.path.abspath(os.path.dirname(__file__))
    subjects_dir = os.path.join(base_dir, 'data', 'dataset_7_subjects')
    train_dir = os.path.join(base_dir, 'data', 'training')

    print("Loading 7-Subject Curriculum Datasets...")
    dfs = []

    # 1. Load directly from the 7 dedicated subject folders
    if os.path.exists(subjects_dir):
        for subj_folder in sorted(os.listdir(subjects_dir)):
            subj_path = os.path.join(subjects_dir, subj_folder)
            if os.path.isdir(subj_path):
                for fname in sorted(os.listdir(subj_path)):
                    if fname.endswith('_dataset.csv'):
                        fpath = os.path.join(subj_path, fname)
                        df = pd.read_csv(fpath)
                        if len(df) > 200:
                            # Stratified uniform sampling across competency ranks
                            step = len(df) / 200.0
                            indices = [min(int(i * step), len(df) - 1) for i in range(200)]
                            df_sample = df.iloc[indices].copy()
                        else:
                            df_sample = df.copy()
                        df_sample['q'] = df_sample['question']
                        dfs.append(df_sample[['q', 'reference_answer', 'student_answer', 'norm_score']])
                        print(f"  [+] Loaded {len(df_sample)} benchmark training pairs (sampled from {len(df)}) from {subj_folder}/{fname}")

    # 2. Fallback to data/training if available
    if not dfs and os.path.exists(train_dir):
        for fname in os.listdir(train_dir):
            if fname.endswith('.csv'):
                fpath = os.path.join(train_dir, fname)
                df = pd.read_csv(fpath)
                df['q'] = df['question'] if 'question' in df.columns else df.get('prompt', '')
                if 'reference_answer' in df.columns and 'student_answer' in df.columns and 'norm_score' in df.columns:
                    dfs.append(df[['q', 'reference_answer', 'student_answer', 'norm_score']])
                    print(f"  [+] Loaded {len(df)} pairs from {fname}")

    if not dfs:
        raise FileNotFoundError("Curriculum training datasets not found in data/dataset_7_subjects/")

    dataset = pd.concat(dfs, ignore_index=True)
    print(f"Total training pairs: {len(dataset)}")

    print("Pre-encoding text representations in batches using Sentence-BERT...")
    from app.evaluator.feature_extractor import get_sbert_model
    model = get_sbert_model()

    questions = [str(r['q']) for _, r in dataset.iterrows()]
    ref_answers = [str(r['reference_answer']) for _, r in dataset.iterrows()]
    student_answers = [str(r['student_answer']) for _, r in dataset.iterrows()]
    contexts = [f"{q} {r}".strip() for q, r in zip(questions, ref_answers)]

    if model is not None:
        student_embs = model.encode(student_answers, batch_size=64, show_progress_bar=False)
        ref_embs = model.encode(ref_answers, batch_size=64, show_progress_bar=False)
        context_embs = model.encode(contexts, batch_size=64, show_progress_bar=False)
    else:
        student_embs = [None] * len(dataset)
        ref_embs = [None] * len(dataset)
        context_embs = [None] * len(dataset)

    print("Extracting 8-Dimensional Feature Matrix across benchmark pairs...")
    X_features = []
    y_scores = []

    for idx, row in dataset.iterrows():
        q_text = str(row['q'])
        ref_text = str(row['reference_answer'])
        ans_text = str(row['student_answer'])
        score = float(row['norm_score'])

        feat_dict = compute_8d_features(
            ans_text,
            ref_text,
            question_text=q_text,
            ocr_confidence=1.0,
            emb_student=student_embs[idx] if model is not None else None,
            emb_ref=ref_embs[idx] if model is not None else None,
            emb_context=context_embs[idx] if model is not None else None
        )
        feat_arr = features_dict_to_array(feat_dict)
        X_features.append(feat_arr)
        y_scores.append(score)

    X = np.array(X_features)
    y = np.array(y_scores)

    print(f"Feature matrix shape: {X.shape}, Target shape: {y.shape}")

    # 80/20 Validation Split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    val_scaler = StandardScaler()
    X_train_scaled = val_scaler.fit_transform(X_train)
    X_test_scaled = val_scaler.transform(X_test)

    val_rf = RandomForestRegressor(
        n_estimators=100,
        max_depth=6,
        min_samples_split=2,
        min_samples_leaf=1,
        random_state=42
    )
    val_rf.fit(X_train_scaled, y_train)
    val_pred = np.clip(val_rf.predict(X_test_scaled), 0.0, 1.0)
    val_mae = mean_absolute_error(y_test, val_pred)
    val_r2 = r2_score(y_test, val_pred)
    print(f"80/20 Validation -> Test MAE: {val_mae:.4f}, Test R2: {val_r2:.4f}")

    # Standard Scaler & Final Model on Full Dataset
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Calibrated Random Forest Regressor
    rf = RandomForestRegressor(
        n_estimators=100,
        max_depth=6,
        min_samples_split=2,
        min_samples_leaf=1,
        random_state=42
    )

    rf.fit(X_scaled, y)

    y_pred = rf.predict(X_scaled)
    y_pred_clipped = np.clip(y_pred, 0.0, 1.0)

    mae = mean_absolute_error(y, y_pred_clipped)
    mse = mean_squared_error(y, y_pred_clipped)
    r2 = r2_score(y, y_pred_clipped)

    print(f"Training Complete! Evaluation Metrics:")
    print(f"Mean Absolute Error (MAE): {mae:.4f}")
    print(f"Mean Squared Error (MSE):  {mse:.4f}")
    print(f"R-Squared (R2):             {r2:.4f}")

    # Feature importances
    feature_names = [
        'semantic_similarity',
        'tfidf_similarity',
        'keyword_coverage',
        'concept_coverage',
        'content_relevance',
        'completeness_score',
        'ocr_confidence',
        'length_factor'
    ]
    print("\n8-D Feature Importances:")
    for name, imp in zip(feature_names, rf.feature_importances_):
        print(f"  {name:22s}: {imp:.4f}")

    # Save model artifact
    models_dir = os.path.join(base_dir, 'models', 'random_forest')
    os.makedirs(models_dir, exist_ok=True)
    model_path = os.path.join(models_dir, 'rf_evaluator.joblib')

    model_payload = {
        'model': rf,
        'scaler': scaler,
        'feature_names': feature_names,
        'metrics': {'mae': mae, 'mse': mse, 'r2': r2, 'val_mae': val_mae, 'val_r2': val_r2, 'dataset_size': len(dataset)}
    }

    joblib.dump(model_payload, model_path)
    print(f"\nModel artifact saved successfully to: {model_path}")
    return model_path

if __name__ == '__main__':
    train_evaluator_model()
