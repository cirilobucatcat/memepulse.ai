from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import StringField, TextAreaField, SelectField, PasswordField, EmailField, BooleanField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional, ValidationError


PLATFORM_CHOICES = [
    ("instagram", "Instagram"),
    ("reddit", "Reddit"),
    ("facebook", "Facebook"),
    ("x", "X (Twitter)"),
]

CATEGORY_CHOICES = [
    ("", "Select a category (optional)"),
    ("reaction", "Reaction"),
    ("text", "Text / Relatable"),
    ("object", "Object / Situation"),
    ("animal", "Animal"),
    ("celebrity", "Celebrity / Person"),
    ("gaming", "Gaming"),
    ("political", "Political / News"),
    ("other", "Other"),
]

AUDIENCE_CHOICES = [
    ("", "Select audience (optional)"),
    ("gen_z", "Gen Z (13–26)"),
    ("millennials", "Millennials (27–42)"),
    ("gen_x", "Gen X (43–58)"),
    ("all", "All ages"),
]


class MemeUploadForm(FlaskForm):
    image = FileField(
        "Meme Image",
        validators=[
            FileRequired(message="Please upload an image."),
            FileAllowed(["jpg", "jpeg", "png", "gif", "webp"], "Images only (JPG, PNG, GIF, WEBP)."),
        ],
    )
    title = StringField("Title", validators=[Optional(), Length(max=200)])
    caption = TextAreaField("Caption", validators=[Optional(), Length(max=2000)])
    category = SelectField("Category", choices=CATEGORY_CHOICES, validators=[Optional()])
    tags = StringField("Tags", validators=[Optional(), Length(max=500)],
                       description="Comma-separated tags, e.g. trending, funny, relatable")
    target_audience = SelectField("Target Audience", choices=AUDIENCE_CHOICES, validators=[Optional()])


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")


class RegisterForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=80)])
    email = EmailField("Email", validators=[DataRequired(), Email()])
    display_name = StringField("Display Name", validators=[Optional(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )


class ProfileForm(FlaskForm):
    display_name = StringField("Display Name", validators=[Optional(), Length(max=120)])
    bio = TextAreaField("Bio", validators=[Optional(), Length(max=500)])
    email = EmailField("Email", validators=[DataRequired(), Email()])
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=80)])


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Current Password", validators=[DataRequired()])
    new_password = PasswordField("New Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm New Password",
        validators=[DataRequired(), EqualTo("new_password", message="Passwords must match.")],
    )
