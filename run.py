import os
from app import create_app, db
from app.models.user import User
from app.models.meme import Meme

app = create_app(os.environ.get("FLASK_ENV", "development"))

@app.shell_context_processor
def make_shell_context():
    return {"db": db, "User": User, "Meme": Meme}


@app.cli.command("init-db")
def init_db():
    """Create all database tables."""
    with app.app_context():
        db.create_all()
        print("✅ Database tables created.")


@app.cli.command("train-model")
def train_model():
    """Train and save the ML popularity model."""
    import subprocess, sys
    result = subprocess.run(
        [sys.executable, "ml_models/train_model.py"],
        capture_output=False,
    )
    if result.returncode == 0:
        print("✅ Model trained successfully.")
    else:
        print("❌ Model training failed.")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True, host="0.0.0.0", port=5000)
