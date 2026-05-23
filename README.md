# 🎭 MemePulse.AI — Meme Popularity Predictor

A full-stack web application that predicts a meme's viral potential across Instagram, Reddit, Facebook, and X (Twitter), with AI-powered caption suggestions.

## ✨ Features

- **📤 Upload & Predict** — Upload any image with a caption and get instant popularity scores for 4 platforms
- **🧠 ML Model** — Gradient Boosting model trained on 5,000 synthetic samples with image & text features
- **🤖 AI Captions** — Claude-powered caption suggestions optimised per platform
- **📊 History** — Browse, filter, and sort all your analysed memes
- **👤 Profile** — Manage account details and change password
- **🔒 Secure** — CSRF protection, bcrypt password hashing, parameterised queries
- **🌟 Glassmorphism UI** — Dark theme with frosted-glass cards and smooth animations

## 🗂 Project Structure

```
meme-predictor/
├── app/
│   ├── __init__.py          # App factory
│   ├── forms.py             # WTForms
│   ├── models/
│   │   ├── user.py          # User model
│   │   └── meme.py          # Meme model
│   ├── routes/
│   │   ├── auth.py          # Login / Register / Logout
│   │   ├── main.py          # Upload + Predict
│   │   ├── history.py       # Meme history
│   │   └── profile.py       # Profile settings
│   ├── services/
│   │   ├── predictor.py     # ML prediction + image/caption analysis
│   │   └── caption_suggester.py  # Claude AI caption generation
│   ├── static/
│   │   └── uploads/         # Uploaded meme images
│   └── templates/
│       ├── base.html
│       ├── index.html       # Upload page
│       ├── result.html      # Prediction results
│       ├── history.html     # History page
│       ├── profile.html     # Profile settings
│       └── auth/
│           ├── login.html
│           └── register.html
├── ml_models/
│   └── train_model.py       # Model training script
├── config.py
├── run.py
├── requirements.txt
└── .env.example
```

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.10+
- PostgreSQL 14+
- Node.js (optional, for Tailwind CLI)

### 2. Clone & Setup

```bash
git clone <your-repo>
cd meme-predictor
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env with your values:
# DATABASE_URL=postgresql://user:pass@localhost:5432/memepulseai_db
# SECRET_KEY=your-secret-key
# ANTHROPIC_API_KEY=sk-ant-...  (optional — enables AI captions)
```

### 4. Setup Database

```bash
# Create the database in PostgreSQL
psql -U postgres -c "CREATE DATABASE meme_predictor;"

# Run migrations
flask db init
flask db migrate -m "Initial tables"
flask db upgrade
```

Or simply run the app (it auto-creates tables):

```bash
python run.py
```

### 5. Train the ML Model

```bash
python ml_models/train_model.py
```

This trains a Gradient Boosting model on 5,000 synthetic meme records and saves it to `ml_models/meme_predictor.joblib`.

### 6. Run the App

```bash
python run.py
# or
flask run
```

Open http://localhost:5000

## 🧠 ML Model Details

### Features Used

| Feature              | Description                           |
| -------------------- | ------------------------------------- |
| `caption_length`     | Character count                       |
| `word_count`         | Word count                            |
| `emoji_count`        | Number of emojis                      |
| `hashtag_count`      | Number of hashtags                    |
| `sentiment_score`    | Positive/negative sentiment (-1 to 1) |
| `subjectivity`       | Opinion vs. factual tone (0–1)        |
| `image_brightness`   | Average pixel brightness (0–1)        |
| `image_colorfulness` | Hasler & Süsstrunk colorfulness (0–1) |
| `has_faces`          | Skin-pixel heuristic (0 or 1)         |
| `aspect_ratio`       | Width / Height                        |
| `hour_posted`        | Hour of upload (0–23)                 |
| `is_weekend`         | Boolean                               |
| `meme_category`      | 0–7 encoded category                  |
| `is_trending_format` | Trending tag detected (0 or 1)        |
| `question_mark`      | Caption ends with ?                   |
| `exclamation_mark`   | Caption contains !                    |
| `relatability_score` | First-person pronoun ratio proxy      |

### Platform-specific Scoring Logic

- **Instagram** — Favours bright, colourful images, faces, emojis, positive sentiment
- **Reddit** — Favours longer captions, wit, subjectivity, weekday uploads
- **Facebook** — Favours positive sentiment, faces, weekend sharing, questions
- **X (Twitter)** — Favours brevity, trending format, hashtags, exclamation

## 🔐 Security

- Passwords hashed with bcrypt (cost factor 12)
- CSRF protection on all forms via Flask-WTF
- File type validation (whitelist: jpg, png, gif, webp)
- Max upload size: 16 MB
- Parameterised SQL via SQLAlchemy ORM
- Login required on all protected routes

## 🌐 Production Deployment

```bash
# With Gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 "run:app"

# Set environment variables
export FLASK_ENV=production
export SECRET_KEY=<strong-random-key>
export DATABASE_URL=<production-db-url>
```

## 📦 Dependencies

| Package          | Purpose            |
| ---------------- | ------------------ |
| Flask            | Web framework      |
| Flask-SQLAlchemy | ORM                |
| Flask-Login      | Session auth       |
| Flask-Bcrypt     | Password hashing   |
| Flask-WTF        | CSRF + forms       |
| Flask-Migrate    | DB migrations      |
| psycopg2-binary  | PostgreSQL driver  |
| Pillow           | Image analysis     |
| scikit-learn     | ML model           |
| anthropic        | Claude AI captions |
| joblib           | Model persistence  |
