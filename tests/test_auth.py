import re

import pytest
from werkzeug.security import generate_password_hash

from bench_bolt import create_app

CREDENTIALS = {"username": "test-coordinator", "password": "test-only-password"}
ENV_SETTINGS = {
    "SECRET_KEY": "synthetic-test-signing-key-only-" * 2,
    "COORDINATOR_USERNAME": CREDENTIALS["username"],
}


@pytest.fixture(scope="module")
def password_hash():
    return generate_password_hash(CREDENTIALS["password"], method="scrypt")


@pytest.fixture
def app(tmp_path, password_hash):
    app = create_app({
        "TESTING": True,
        "DATABASE": tmp_path / "test.sqlite",
        **ENV_SETTINGS,
        "COORDINATOR_PASSWORD_HASH": password_hash,
    })
    calls = []
    app.config["INQUIRY_CALLS"] = calls

    def probe(**kwargs):
        calls.append(kwargs)
        return "Private inquiry probe"

    app.add_url_rule("/inquiries/_auth-probe", "queue_probe", probe, methods=["GET", "POST"])
    app.add_url_rule("/inquiries/_auth-probe/<int:inquiry_id>", "detail_probe", probe)
    app.add_url_rule(
        "/inquiries/_auth-probe/<int:inquiry_id>/status", "status_probe", probe, methods=["POST"]
    )
    app.add_url_rule("/inquiries/_auth-probe/future/nested", "future_probe", probe, methods=["PATCH"])
    app.add_url_rule("/inquiries-public", "public_probe", lambda: "Public probe")
    return app


def token_from(response):
    return re.search(rb'name="csrf_token" value="([^"]+)"', response.data)[1].decode()


def log_in(client):
    token = token_from(client.get("/login"))
    response = client.post("/login", data={**CREDENTIALS, "csrf_token": token})
    return response, token


def test_public_pages_and_login_logout(app):
    client = app.test_client()
    assert client.get("/").status_code == 200
    assert client.get("/inquiries-public").status_code == 200

    response, old_token = log_in(client)
    assert response.status_code == 303
    assert response.location == "/"
    cookie = response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert "; Secure" not in cookie
    assert CREDENTIALS["password"] not in cookie

    response = client.get("/inquiries/_auth-probe/12")
    assert response.data == b"Private inquiry probe"
    assert response.cache_control.no_store
    assert client.get("/logout").status_code == 405
    assert client.post("/logout").status_code == 400
    assert client.get("/inquiries/_auth-probe").status_code == 200

    token = token_from(client.get("/"))
    assert token != old_token
    assert client.post("/logout", data={"csrf_token": token}).status_code == 303
    assert client.get("/inquiries/_auth-probe").location == "/login"


@pytest.mark.parametrize(("method", "path", "status"), [
    ("GET", "/inquiries/_auth-probe", 302),
    ("GET", "/inquiries/_auth-probe/12", 302),
    ("HEAD", "/inquiries/_auth-probe/12", 302),
    ("POST", "/inquiries/_auth-probe", 403),
    ("POST", "/inquiries/_auth-probe/12/status", 403),
    ("PATCH", "/inquiries/_auth-probe/future/nested", 403),
])
def test_unauthorized_direct_requests(app, method, path, status):
    client = app.test_client()
    token = token_from(client.get("/login"))
    response = client.open(path, method=method, data={"csrf_token": token})
    assert response.status_code == status
    if status == 302:
        assert response.location == "/login"
    assert b"Private inquiry probe" not in response.data
    assert app.config["INQUIRY_CALLS"] == []


@pytest.mark.parametrize(("method", "path"), [
    ("POST", "/inquiries/_auth-probe"),
    ("POST", "/inquiries/_auth-probe/12/status"),
    ("PATCH", "/inquiries/_auth-probe/future/nested"),
])
def test_authenticated_writes_require_current_csrf_token(app, method, path):
    client = app.test_client()
    response, login_token = log_in(client)
    assert response.status_code == 303

    assert client.open(path, method=method).status_code == 400
    for invalid_token in (login_token, "invalid", "é"):
        response = client.open(path, method=method, data={"csrf_token": invalid_token})
        assert response.status_code == 400
    assert app.config["INQUIRY_CALLS"] == []

    token = token_from(client.get("/"))
    response = client.open(path, method=method, data={"csrf_token": token})
    assert response.status_code == 200
    assert len(app.config["INQUIRY_CALLS"]) == 1


def test_login_rejects_missing_and_forged_csrf_tokens(app):
    client = app.test_client()
    other_client = app.test_client()
    other_token = token_from(other_client.get("/login"))
    token_from(client.get("/login"))
    for data in (CREDENTIALS, {**CREDENTIALS, "csrf_token": other_token}):
        response = client.post("/login", data=data)
        assert response.status_code == 400
        assert b"Invalid form token" in response.data
    assert client.get("/inquiries/_auth-probe").location == "/login"


@pytest.mark.parametrize("wrong_field", ["username", "password"])
def test_bad_credentials_show_same_generic_error(app, wrong_field):
    client = app.test_client()
    token = token_from(client.get("/login"))
    response = client.post("/login", data={
        **CREDENTIALS, wrong_field: "wrong", "csrf_token": token,
    })
    assert response.status_code == 400
    assert b"Invalid username or password." in response.data
    assert client.get("/inquiries/_auth-probe").location == "/login"


def test_environment_configures_secure_production_session(monkeypatch, tmp_path, password_hash):
    monkeypatch.delenv("BENCH_BOLT_ENV", raising=False)
    for name, value in {**ENV_SETTINGS, "COORDINATOR_PASSWORD_HASH": password_hash}.items():
        monkeypatch.setenv(f"BENCH_BOLT_{name}", value)
    app = create_app({"DATABASE": tmp_path / "prod.sqlite"})
    client = app.test_client()
    response = client.get("/login", base_url="https://localhost")
    response = client.post(
        "/login", base_url="https://localhost",
        data={**CREDENTIALS, "csrf_token": token_from(response)},
    )
    assert response.status_code == 303
    cookie = response.headers["Set-Cookie"]
    for attribute in ("Secure", "HttpOnly", "SameSite=Lax"):
        assert attribute in cookie


@pytest.mark.parametrize(("setting", "value"), [
    ("SECRET_KEY", None),
    ("SECRET_KEY", "too-short"),
    ("COORDINATOR_USERNAME", None),
    ("COORDINATOR_PASSWORD_HASH", None),
    ("COORDINATOR_PASSWORD_HASH", "plaintext"),
])
def test_bad_production_configuration_fails_at_startup(tmp_path, password_hash, setting, value):
    database = tmp_path / "prod.sqlite"
    with pytest.raises(RuntimeError):
        create_app({
            "AUTH_ENV": "production",
            "DATABASE": database,
            **ENV_SETTINGS,
            "COORDINATOR_PASSWORD_HASH": password_hash,
            setting: value,
        })
    assert not database.exists()


def test_development_with_no_credentials_denies_login_and_inquiry_access(tmp_path):
    app = create_app({
        "AUTH_ENV": "development", "DATABASE": tmp_path / "dev.sqlite",
        "SECRET_KEY": None, "COORDINATOR_USERNAME": None, "COORDINATOR_PASSWORD_HASH": None,
    })
    client = app.test_client()
    assert b"Coordinator login is unavailable." in client.get("/login").data
    assert client.post("/login", data=CREDENTIALS).status_code == 400
    assert client.get("/inquiries/_auth-probe").location == "/login"

