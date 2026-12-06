"""Smoke-test a local image with a disposable container and SQLite volume."""

import http.client
import json
import os
import re
import secrets
import subprocess
import sys
from http.cookies import SimpleCookie
from time import monotonic, sleep
from urllib.parse import urlencode

from werkzeug.security import generate_password_hash


def docker(*args, env=None):
    return subprocess.check_output(["docker", *args], env=env, text=True).strip()


def request(port, method, path, *, form=None, cookie=None):
    headers = {}
    if form is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if cookie is not None:
        headers["Cookie"] = cookie
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        body = urlencode(form) if form is not None else None
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        return response.status, response.headers, response.read()
    finally:
        connection.close()


def wait_for_health(port):
    deadline = monotonic() + 30
    while True:
        try:
            status, _, body = request(port, "GET", "/healthz")
        except (OSError, http.client.HTTPException):
            if monotonic() >= deadline:
                raise
            sleep(0.25)
        else:
            assert status == 200, status
            assert json.loads(body) == {"status": "ok"}, body
            return


def session_cookie(headers):
    cookie = SimpleCookie(headers["Set-Cookie"])["session"]
    assert cookie["secure"] and cookie["httponly"], "Expected a secure production session cookie"
    return f"session={cookie.coded_value}"


def verify_auth(port, username, password):
    for path in ("/inquiries", "/inquiries/new", "/inquiries/1"):
        status, headers, _ = request(port, "GET", path)
        assert status == 302 and headers["Location"] == "/login", (path, status)

    status, headers, body = request(port, "GET", "/login")
    assert status == 200, status
    token = re.search(rb'name="csrf_token" value="([^"]+)"', body)
    assert token is not None, "Expected a CSRF token on the login form"
    form_token = {"csrf_token": token[1].decode()}
    # The raw client returns Secure cookies only over this disposable loopback connection.
    cookie = session_cookie(headers)
    for path in ("/inquiries", "/inquiries/1/status"):
        status, _, _ = request(port, "POST", path, form=form_token, cookie=cookie)
        assert status == 403, (path, status)

    status, headers, _ = request(
        port, "POST", "/login",
        form={**form_token, "username": username, "password": password}, cookie=cookie,
    )
    assert status == 303 and headers["Location"] == "/", status
    status, _, body = request(port, "GET", "/", cookie=session_cookie(headers))
    assert status == 200 and b"Log out" in body, "Login did not establish a coordinator session"


def sqlite_state(container):
    result = docker(
        "exec", container, "python", "-c",
        """import json, os, sqlite3
from pathlib import Path
uid = next(line.split()[1] for line in Path("/proc/1/status").read_text().splitlines()
           if line.startswith("Uid:"))
assert int(uid) != 0 and os.geteuid() != 0, "Container must run as a non-root user"
with sqlite3.connect("file:/app/instance/bench_bolt.sqlite?mode=ro", uri=True) as db:
    inquiry_count = db.execute("SELECT COUNT(*) FROM inquiries").fetchone()[0]
    attempts = db.execute("SELECT attempts FROM coordinator_login_limit").fetchall()
    print(json.dumps([inquiry_count, attempts]))
""",
    )
    return json.loads(result)


def run_smoke_test(image):
    run_id = secrets.token_hex(8)
    container = f"bench-bolt-smoke-{run_id}"
    volume = f"{container}-data"
    username = f"ci-{run_id}"
    password = secrets.token_urlsafe(32)
    settings = {
        "BENCH_BOLT_ENV": "production",
        "BENCH_BOLT_SECRET_KEY": secrets.token_urlsafe(32),
        "BENCH_BOLT_COORDINATOR_USERNAME": username,
        "BENCH_BOLT_COORDINATOR_PASSWORD_HASH": generate_password_hash(password, method="scrypt"),
    }

    def start():
        docker(
            "run", "--detach", "--name", container,
            "--memory", "192m", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--publish", "127.0.0.1::8000", "--volume", f"{volume}:/app/instance",
            *(arg for key in settings for arg in ("--env", key)),
            image, env={**os.environ, **settings},
        )
        port = int(docker("port", container, "8000/tcp").rsplit(":", 1)[1])
        wait_for_health(port)
        return port

    docker("volume", "create", volume)
    try:
        port = start()
        assert sqlite_state(container) == [0, []], "Expected a freshly initialized database"
        verify_auth(port, username, password)
        # A successful login records an attempt in SQLite. Use it to verify persistence.
        assert sqlite_state(container) == [0, [[1]]], "Expected a persisted login attempt"
        docker("rm", "--force", container)
        start()
        assert sqlite_state(container) == [0, [[1]]], "Database state was lost on recreation"
    except Exception:
        subprocess.run(["docker", "logs", container], check=False)
        raise
    finally:
        subprocess.run(
            ["docker", "rm", "--force", container], check=False, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        docker("volume", "rm", volume)
    print("Container smoke checks passed, including login and SQLite persistence.")


if __name__ == "__main__":
    run_smoke_test(sys.argv[1])
