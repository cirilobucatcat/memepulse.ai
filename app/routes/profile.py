from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from app import db
from app.models.user import User
from app.forms import ProfileForm, ChangePasswordForm

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/", methods=["GET", "POST"])
@login_required
def profile():
    profile_form = ProfileForm(obj=current_user)
    password_form = ChangePasswordForm()

    return render_template(
        "profile.html",
        profile_form=profile_form,
        password_form=password_form,
    )


@profile_bp.route("/update", methods=["POST"])
@login_required
def update_profile():
    form = ProfileForm()
    if form.validate_on_submit():
        new_username = form.username.data.strip().lower()
        new_email = form.email.data.strip().lower()

        # Check uniqueness (exclude self)
        if new_username != current_user.username:
            if User.query.filter_by(username=new_username).first():
                flash("That username is already taken.", "error")
                return redirect(url_for("profile.profile"))

        if new_email != current_user.email:
            if User.query.filter_by(email=new_email).first():
                flash("That email is already registered.", "error")
                return redirect(url_for("profile.profile"))

        current_user.username = new_username
        current_user.email = new_email
        current_user.display_name = form.display_name.data.strip() if form.display_name.data else current_user.display_name
        current_user.bio = form.bio.data.strip() if form.bio.data else ""

        db.session.commit()
        flash("Profile updated successfully! ✅", "success")
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f"{field.replace('_', ' ').title()}: {error}", "error")

    return redirect(url_for("profile.profile"))


@profile_bp.route("/change-password", methods=["POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Current password is incorrect.", "error")
            return redirect(url_for("profile.profile"))

        current_user.set_password(form.new_password.data)
        db.session.commit()
        flash("Password changed successfully! 🔒", "success")
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f"{error}", "error")

    return redirect(url_for("profile.profile"))
