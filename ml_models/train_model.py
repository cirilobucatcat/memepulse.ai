"""
Meme Popularity Prediction Model
---------------------------------
Trains a Random Forest Regressor on synthetic feature data to predict
popularity scores (0–100) for four platforms: Instagram, Reddit, Facebook, X.

Run this once before starting the Flask app:
    python ml_models/train_model.py
"""
import os
import sys
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.multioutput import MultiOutputRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import root_mean_squared_error

SEED = 42
np.random.seed(SEED)

N_SAMPLES = 5000
PLATFORMS = ["instagram", "reddit", "facebook", "x"]
MODEL_PATH = os.path.join(os.path.dirname(__file__), "meme_predictor.joblib")


# ─────────────────────────────────────────────────────────────
# Feature engineering helpers
# ─────────────────────────────────────────────────────────────

def generate_synthetic_dataset(n: int = N_SAMPLES) -> pd.DataFrame:
    """
    Generate synthetic meme features and platform popularity scores.
    Each row represents one meme upload with extracted features.
    """
    # ── Input features ──────────────────────────────────────
    caption_length      = np.random.randint(0, 280, n)          # chars
    word_count          = np.random.randint(0, 50, n)           # words
    emoji_count         = np.random.poisson(1.5, n)             # emojis
    hashtag_count       = np.random.poisson(3, n)               # hashtags
    sentiment_score     = np.random.uniform(-1, 1, n)           # -1 neg → 1 pos
    subjectivity        = np.random.uniform(0, 1, n)            # 0 obj → 1 subj
    image_brightness    = np.random.uniform(0, 1, n)            # 0 dark → 1 bright
    image_colorfulness  = np.random.uniform(0, 1, n)            # 0 dull → 1 vivid
    has_faces           = np.random.binomial(1, 0.4, n)         # bool
    aspect_ratio        = np.random.choice([1.0, 0.8, 1.91], n) # square/portrait/landscape
    hour_posted         = np.random.randint(0, 24, n)           # 0-23
    is_weekend          = np.random.binomial(1, 0.29, n)        # bool
    meme_category       = np.random.randint(0, 8, n)            # 0-7 (reaction, text, etc.)
    is_trending_format  = np.random.binomial(1, 0.25, n)        # bool
    question_mark       = np.random.binomial(1, 0.2, n)         # ends in ?
    exclamation_mark    = np.random.binomial(1, 0.3, n)         # ends in !
    relatability_score  = np.random.uniform(0, 1, n)            # human-judged relatability proxy

    df = pd.DataFrame({
        "caption_length":     caption_length,
        "word_count":         word_count,
        "emoji_count":        emoji_count,
        "hashtag_count":      hashtag_count,
        "sentiment_score":    sentiment_score,
        "subjectivity":       subjectivity,
        "image_brightness":   image_brightness,
        "image_colorfulness": image_colorfulness,
        "has_faces":          has_faces.astype(float),
        "aspect_ratio":       aspect_ratio,
        "hour_posted":        hour_posted,
        "is_weekend":         is_weekend.astype(float),
        "meme_category":      meme_category,
        "is_trending_format": is_trending_format.astype(float),
        "question_mark":      question_mark.astype(float),
        "exclamation_mark":   exclamation_mark.astype(float),
        "relatability_score": relatability_score,
    })

    # ── Synthetic target scores ──────────────────────────────
    # Platform-specific weights reflecting real platform behaviour

    def base_score(df):
        """Common virality signal."""
        return (
            12 * relatability_score
            + 8  * (sentiment_score + 1) / 2      # normalise to 0-1
            + 6  * np.clip(image_colorfulness, 0, 1)
            + 5  * (emoji_count / 5)
            + 4  * is_trending_format
            + 3  * has_faces
            + 2  * is_weekend
            + np.random.normal(0, 5, n)
        )

    base = base_score(df)

    # Instagram: loves bright, colourful, faces, positive, short captions
    ig = (
        base
        + 15 * image_brightness
        + 12 * image_colorfulness
        + 10 * has_faces
        + 5  * (sentiment_score + 1) / 2
        - 0.05 * caption_length
        + 3  * (emoji_count / 3)
        + 5  * ((hour_posted >= 9) & (hour_posted <= 11)).astype(float)
        + 5  * ((hour_posted >= 18) & (hour_posted <= 21)).astype(float)
        + np.random.normal(0, 4, n)
    )

    # Reddit: loves wit, longer captions, relatability, weekday peaks
    rdt = (
        base
        + 15 * subjectivity
        + 10 * relatability_score
        + 0.04 * caption_length
        + 0.3  * word_count
        - 4  * has_faces              # Reddit prefers text memes
        - 3  * (emoji_count / 3)
        + 4  * ((hour_posted >= 10) & (hour_posted <= 14)).astype(float)
        - 3  * is_weekend
        + np.random.normal(0, 4, n)
    )

    # Facebook: loves positive sentiment, faces, shares-friendly, longer
    fb = (
        base
        + 15 * (sentiment_score + 1) / 2
        + 12 * has_faces
        + 6  * is_weekend
        + 0.03 * caption_length
        + 4  * ((hour_posted >= 12) & (hour_posted <= 15)).astype(float)
        + 4  * question_mark
        + np.random.normal(0, 4, n)
    )

    # X (Twitter): loves brevity, hashtags, trending, wit, timing
    tw = (
        base
        + 15 * is_trending_format
        + 10 * (hashtag_count / 5)
        + 8  * exclamation_mark
        + 5  * question_mark
        - 0.06 * caption_length       # shorter is better
        + 6  * ((hour_posted >= 8)  & (hour_posted <= 10)).astype(float)
        + 6  * ((hour_posted >= 20) & (hour_posted <= 23)).astype(float)
        + np.random.normal(0, 4, n)
    )

    # Clip scores to [0, 100]
    for arr, col in zip([ig, rdt, fb, tw], PLATFORMS):
        df[f"score_{col}"] = np.clip(arr, 0, 100)

    return df


# ─────────────────────────────────────────────────────────────
# Train & save
# ─────────────────────────────────────────────────────────────

FEATURE_COLS = [
    "caption_length", "word_count", "emoji_count", "hashtag_count",
    "sentiment_score", "subjectivity", "image_brightness", "image_colorfulness",
    "has_faces", "aspect_ratio", "hour_posted", "is_weekend",
    "meme_category", "is_trending_format", "question_mark", "exclamation_mark",
    "relatability_score",
]
TARGET_COLS = [f"score_{p}" for p in PLATFORMS]


def train() -> None:
    print("Generating synthetic dataset …")
    df = generate_synthetic_dataset(N_SAMPLES)

    X = df[FEATURE_COLS]
    y = df[TARGET_COLS]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=SEED)

    print("Training model …")
    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("model", MultiOutputRegressor(
            GradientBoostingRegressor(
                n_estimators=200,
                max_depth=5,
                learning_rate=0.08,
                subsample=0.85,
                random_state=SEED,
            )
        )),
    ])

    pipeline.fit(X_train, y_train)

    # Evaluation
    preds = pipeline.predict(X_test)
    for i, col in enumerate(TARGET_COLS):
        rmse = root_mean_squared_error(y_test.iloc[:, i], preds[:, i])

        print(f"  {col}: RMSE = {rmse:.2f}")

    # Persist
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump({"pipeline": pipeline, "feature_cols": FEATURE_COLS, "platforms": PLATFORMS}, MODEL_PATH)
    print(f"\nModel saved → {MODEL_PATH}")


if __name__ == "__main__":
    train()
