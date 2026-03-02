from flask import Blueprint, render_template

training_bp = Blueprint(
    "training",
    __name__,
    template_folder="templates",
    static_folder="static"
)

@training_bp.route("/")
def home():
    return render_template("training/index.html")
