import json
from datetime import datetime
from app import db


class Meme(db.Model):
    __tablename__ = "memes"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)

    # Content
    title = db.Column(db.String(200), nullable=True)
    caption = db.Column(db.Text, nullable=True)
    image_filename = db.Column(db.String(500), nullable=False)
    image_url = db.Column(db.String(1000), nullable=True)

    # Metadata
    category = db.Column(db.String(100), nullable=True)
    tags = db.Column(db.String(500), nullable=True)  # comma-separated
    target_audience = db.Column(db.String(100), nullable=True)

    # Prediction results stored as JSON
    prediction_results = db.Column(db.Text, nullable=True)  # JSON string
    overall_score = db.Column(db.Float, nullable=True)
    virality_label = db.Column(db.String(50), nullable=True)  # Low/Medium/High/Viral

    # Caption suggestions stored as JSON array
    caption_suggestions = db.Column(db.Text, nullable=True)

    # Image analysis features
    image_brightness = db.Column(db.Float, nullable=True)
    image_colorfulness = db.Column(db.Float, nullable=True)
    has_faces = db.Column(db.Boolean, nullable=True)
    sentiment_score = db.Column(db.Float, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    @property
    def platform_scores(self) -> dict:
        if self.prediction_results:
            try:
                return json.loads(self.prediction_results)
            except (json.JSONDecodeError, TypeError):
                return {}
        return {}

    @platform_scores.setter
    def platform_scores(self, value: dict) -> None:
        self.prediction_results = json.dumps(value)

    @property
    def suggestions_list(self) -> list:
        if self.caption_suggestions:
            try:
                return json.loads(self.caption_suggestions)
            except (json.JSONDecodeError, TypeError):
                return []
        return []

    @suggestions_list.setter
    def suggestions_list(self, value: list) -> None:
        self.caption_suggestions = json.dumps(value)

    @property
    def tags_list(self) -> list:
        if self.tags:
            return [t.strip() for t in self.tags.split(",") if t.strip()]
        return []

    def virality_color(self) -> str:
        mapping = {
            "Viral": "text-pink-400",
            "High": "text-cyan-400",
            "Medium": "text-yellow-400",
            "Low": "text-red-400",
        }
        return mapping.get(self.virality_label, "text-gray-400")

    def __repr__(self) -> str:
        return f"<Meme {self.id} by user {self.user_id}>"
