import hmac
import os
import re
import secrets
from datetime import timedelta

from flask import (
    Blueprint, abort, current_app, redirect, render_template, request, session, url_for,
)
from werkzeug.security import check_password_hash

from .login_limit import reserve_login_attempt

auth = Blueprint("auth", __name__)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}
PASSWORD_HASH = re.compile(r"scrypt:32768:8:1\$[a-zA-Z0-9]{16,}\$[a-f0-9]{128}")


def init_app(app, test_config):
    testing = test_config is not None and test_config.get("TESTING")
    app.config.from_mapping(
        AUTH_ENV="development" if testing else os.environ.get("BENCH_BOLT_ENV", "production"),
        SECRET_KEY=None if testing else os.environ.get("BENCH_BOLT_SECRET_KEY"),
        COORDINATOR_USERNAME=None if testing else os.environ.get("BENCH_BOLT_COORDINATOR_USERNAME"),
        COORDINATOR_PASSWORD_HASH=None if testing else os.environ.get("BENCH_BOLT_COORDINATOR_PASSWORD_HASH"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        SESSION_REFRESH_EACH_REQUEST=False,
    )
    if test_config is not None:
        app.config.update(test_config)

    mode = app.config["AUTH_ENV"]
    if mode not in ("production", "development"):
        raise RuntimeError("Set AUTH_ENV to production or development.")
    app.config["SESSION_COOKIE_SECURE"] = mode == "production"

    secret = app.config["SECRET_KEY"]
    username = app.config["COORDINATOR_USERNAME"]
    password_hash = app.config["COORDINATOR_PASSWORD_HASH"]
    account_configured = bool(username and username.strip() and password_hash)
    if mode == "production" or any((secret, username, password_hash)):
        if not secret or len(secret.strip()) < 32:
            raise RuntimeError("Set BENCH_BOLT_SECRET_KEY to a random secret of at least 32 characters.")
        if not account_configured or not PASSWORD_HASH.fullmatch(password_hash):
            raise RuntimeError(
                "Set the coordinator username and a Werkzeug scrypt password hash."
            )

    app.register_blueprint(auth)
    app.before_request(protect_request)
    app.after_request(prevent_private_caching)
    app.jinja_env.globals.update(csrf_token=csrf_token, coordinator_signed_in=signed_in)


def account_signature():
    # Changing the configured username or hash invalidates old signed sessions.
    config = current_app.config
    password_hash = config["COORDINATOR_PASSWORD_HASH"]
    if not password_hash:
        return None
    account = f"{config['COORDINATOR_USERNAME']}\n{password_hash}"
    return hmac.digest(current_app.secret_key.encode(), account.encode(), "sha256").hex()


def signed_in():
    signature = account_signature()
    return signature is not None and hmac.compare_digest(
        session.get("coordinator", ""), signature
    )


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def is_inquiry_path():
    return request.path == "/inquiries" or request.path.startswith("/inquiries/")


def protect_request():
    if is_inquiry_path() and not signed_in():
        if request.method in {"GET", "HEAD"}:
            return redirect(url_for("auth.login"))
        abort(403)

    if request.method not in SAFE_METHODS:
        expected = session.get("csrf_token")
        submitted = request.form.get("csrf_token", "")
        if not expected or not hmac.compare_digest(expected.encode(), submitted.encode()):
            abort(400, description="Invalid form token. Reload the page and try again.")


def prevent_private_caching(response):
    if is_inquiry_path() or request.blueprint == "auth" or "coordinator" in session:
        response.cache_control.no_store = True
    return response


@auth.route("/login", methods=["GET", "POST"])
def login():
    username = current_app.config["COORDINATOR_USERNAME"]
    password_hash = current_app.config["COORDINATOR_PASSWORD_HASH"]
    if not password_hash:
        return render_template("login.html", login_available=False)
    if request.method == "POST":
        retry_after = reserve_login_attempt()
        if retry_after:
            return render_template(
                "login.html", login_available=True,
                error="Too many login attempts. Wait a few minutes and try again.",
            ), 429, {"Retry-After": str(retry_after)}
        password_ok = check_password_hash(password_hash, request.form.get("password", ""))
        username_ok = hmac.compare_digest(
            username.encode(), request.form.get("username", "").encode()
        )
        if password_ok and username_ok:
            session.clear()
            session.permanent = True
            session["coordinator"] = account_signature()
            return redirect(url_for("index"), code=303)
        return render_template(
            "login.html", login_available=True, error="Invalid username or password."
        ), 400
    return render_template("login.html", login_available=True)


@auth.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"), code=303)
