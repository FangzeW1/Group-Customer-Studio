import re

from werkzeug.security import generate_password_hash

from bench_bolt import create_app, login_limit


def test_public_health_check_has_only_status(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": tmp_path / "health.sqlite"})
    response = app.test_client().get("/healthz")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}
    assert "Set-Cookie" not in response.headers


def test_login_limit_is_shared_and_expires(tmp_path, monkeypatch):
    config = {
        "TESTING": True,
        "DATABASE": tmp_path / "limit.sqlite",
        "SECRET_KEY": "synthetic-signing-key-for-tests-only",
        "COORDINATOR_USERNAME": "test-coordinator",
        "COORDINATOR_PASSWORD_HASH": generate_password_hash("test-only-password", method="scrypt"),
    }
    now = 1000
    monkeypatch.setattr(login_limit, "time", lambda: now)

    def attempt(app, address_suffix, password):
        client = app.test_client()
        page = client.get("/login")
        token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)[1].decode()
        return client.post(
            "/login",
            data={"username": "test-coordinator", "password": password, "csrf_token": token},
            headers={
                "X-Forwarded-For": f"203.0.113.{address_suffix}",
                "Forwarded": f"for=203.0.113.{address_suffix}",
                "X-Real-IP": f"203.0.113.{address_suffix}",
            },
            environ_overrides={"REMOTE_ADDR": f"192.0.2.{address_suffix}"},
        )

    app = create_app(config)
    assert app.test_client().post("/login").status_code == 400

    for attempt_number in range(login_limit.ATTEMPT_LIMIT):
        response = attempt(app, attempt_number, "wrong")
        assert response.status_code == 400
        assert b"Invalid username or password" in response.data

    restarted_app = create_app(config)
    response = attempt(restarted_app, 50, "test-only-password")
    assert response.status_code == 429
    assert response.headers["Retry-After"] == str(login_limit.WINDOW_SECONDS)
    assert response.cache_control.no_store

    now += login_limit.WINDOW_SECONDS - 1
    response = attempt(app, 51, "test-only-password")
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "1"

    now += 1
    assert attempt(restarted_app, 52, "test-only-password").status_code == 303
