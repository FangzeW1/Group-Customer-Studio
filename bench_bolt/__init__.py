from pathlib import Path

from flask import Flask, render_template

from . import auth, db
from .coordinator import inquiries


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(DATABASE=Path(app.instance_path) / "bench_bolt.sqlite")
    auth.init_app(app, test_config)

    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    app.register_blueprint(inquiries)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/healthz")
    def health():
        return {"status": "ok"}

    return app
