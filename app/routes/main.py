import os
import uuid
import logging
from flask import (
    Blueprint, render_template, redirect, url_for, flash,
    request, current_app, jsonify,
)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from app import db
from app.models.meme import Meme
from app.forms import MemeUploadForm
from app.services.predictor import predict_meme
from app.services.caption_suggester import generate_caption_suggestions

logger = logging.getLogger(__name__)
main_bp = Blueprint("main", __name__)


def _allowed_file(filename: str) -> bool:
    allowed = current_app.config.get("ALLOWED_EXTENSIONS", {"png", "jpg", "jpeg", "gif", "webp"})
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed


def _save_image(file_storage) -> tuple[str, str]:
    """Save uploaded image; returns (filename, absolute_path)."""
    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    abs_path = os.path.join(upload_dir, filename)
    file_storage.save(abs_path)
    return filename, abs_path


@main_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    form = MemeUploadForm()
    meme = None  # result object passed to template

    if form.validate_on_submit():
        file = form.image.data
        if not _allowed_file(file.filename):
            flash("Unsupported file type. Please upload JPG, PNG, GIF, or WEBP.", "error")
            return render_template("index.html", form=form, meme=None)

        try:
            filename, abs_path = _save_image(file)

            # Run predictions
            result = predict_meme(
                image_path=abs_path,
                caption=form.caption.data or "",
                category=form.category.data or "",
                tags=form.tags.data or "",
                target_audience=form.target_audience.data or "",
                model_path=current_app.config.get("ML_MODEL_PATH", ""),
            )

            # Generate caption suggestions
            api_key = current_app.config.get("ANTHROPIC_API_KEY", "")
            suggestions = generate_caption_suggestions(
                caption=form.caption.data or "",
                category=form.category.data or "",
                platform_scores=result["platform_scores"],
                virality_label=result["virality_label"],
                api_key=api_key,
            )

            # Persist to DB
            meme_record = Meme(
                user_id=current_user.id,
                title=form.title.data or "Untitled Meme",
                caption=form.caption.data or "",
                image_filename=filename,
                category=form.category.data or "",
                tags=form.tags.data or "",
                target_audience=form.target_audience.data or "",
                overall_score=result["overall_score"],
                virality_label=result["virality_label"],
                image_brightness=result["image_features"].get("brightness"),
                image_colorfulness=result["image_features"].get("colorfulness"),
                has_faces=bool(result["image_features"].get("has_faces")),
                sentiment_score=result["caption_features"].get("sentiment_score"),
            )
            meme_record.platform_scores = result["platform_scores"]
            meme_record.suggestions_list = suggestions

            db.session.add(meme_record)
            db.session.commit()

            flash("Prediction complete! 🎯", "success")
            return redirect(url_for("main.result", meme_id=meme_record.id))

        except Exception as exc:
            logger.exception("Prediction error: %s", exc)
            flash("Something went wrong during prediction. Please try again.", "error")

    return render_template("index.html", form=form, meme=None)


@main_bp.route("/result/<int:meme_id>")
@login_required
def result(meme_id: int):
    meme = Meme.query.filter_by(id=meme_id, user_id=current_user.id).first_or_404()
    return render_template("result.html", meme=meme)


@main_bp.route("/delete/<int:meme_id>", methods=["POST"])
@login_required
def delete_meme(meme_id: int):
    meme = Meme.query.filter_by(id=meme_id, user_id=current_user.id).first_or_404()
    # Remove image file
    try:
        img_path = os.path.join(current_app.config["UPLOAD_FOLDER"], meme.image_filename)
        if os.path.exists(img_path):
            os.remove(img_path)
    except Exception:
        pass
    db.session.delete(meme)
    db.session.commit()
    flash("Meme deleted.", "info")
    return redirect(url_for("history.history"))
