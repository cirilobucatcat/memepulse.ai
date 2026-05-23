from flask import Blueprint, render_template, request
from flask_login import login_required, current_user

from app.models.meme import Meme

history_bp = Blueprint("history", __name__)

PER_PAGE = 12


@history_bp.route("/")
@login_required
def history():
    page = request.args.get("page", 1, type=int)
    sort = request.args.get("sort", "newest")
    platform_filter = request.args.get("platform", "all")
    label_filter = request.args.get("label", "all")

    query = Meme.query.filter_by(user_id=current_user.id)

    if label_filter != "all":
        query = query.filter_by(virality_label=label_filter)

    if sort == "oldest":
        query = query.order_by(Meme.created_at.asc())
    elif sort == "score_high":
        query = query.order_by(Meme.overall_score.desc())
    elif sort == "score_low":
        query = query.order_by(Meme.overall_score.asc())
    else:  # newest
        query = query.order_by(Meme.created_at.desc())

    pagination = query.paginate(page=page, per_page=PER_PAGE, error_out=False)
    memes = pagination.items

    # Stats for the header cards
    all_memes = Meme.query.filter_by(user_id=current_user.id).all()
    stats = {
        "total": len(all_memes),
        "viral": sum(1 for m in all_memes if m.virality_label == "Viral"),
        "high": sum(1 for m in all_memes if m.virality_label == "High"),
        "avg_score": round(sum(m.overall_score or 0 for m in all_memes) / max(len(all_memes), 1), 1),
    }

    return render_template(
        "history.html",
        memes=memes,
        pagination=pagination,
        stats=stats,
        sort=sort,
        label_filter=label_filter,
    )
