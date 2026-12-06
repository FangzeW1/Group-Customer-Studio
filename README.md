# Group-Customer-Studio

Bench & Bolt is a fictional repair-inquiry queue for IS218. See [SPEC.md](SPEC.md)
for the proposed workflow and [the integration guide](DEVELOPER.md) for the shared
functions and route proposals.

## Run locally

From the repository root with Python 3.10 or later:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, use `python -m venv .venv` and activate it with
`.venv\Scripts\Activate.ps1`.

Generate a random signing secret and a Werkzeug scrypt hash. The second command
prompts for the coordinator password without echoing it.

```sh
python -c "import secrets; print(secrets.token_urlsafe(32))"
python -c "from getpass import getpass; from werkzeug.security import generate_password_hash; print(generate_password_hash(getpass('Coordinator password: '), method='scrypt'))"
```

On Bash, copy `.env.example` to `.env`. In your private copy, replace the
placeholders with the generated secret, your chosen username, and the generated
hash. Keep the hash single-quoted so the shell preserves its dollar signs. The
app reads process environment variables. Load the file and start the server:

```sh
set -a
source ./.env
set +a
python -m flask --app bench_bolt run --host 127.0.0.1
```

On PowerShell, set the four variables in the current shell with
`$env:VARIABLE_NAME = 'value'` using the names in `.env.example`, then run the
same Flask command. Keep the plaintext password out of environment variables
and files.

Open http://127.0.0.1:5000/ and choose **Coordinator login**. The app creates
`instance/bench_bolt.sqlite` on first startup and reuses it on subsequent runs.
Use synthetic data and keep the development server on loopback.

Run all tests with `python -m pytest`. Tests use temporary SQLite files and
configure their own credentials where needed.

## Production configuration

The application defaults to production mode. Set all three credential and
secret variables through the deployment environment and serve the app over
HTTPS. Startup fails if the username, supported password hash, or signing secret
is missing or invalid. Production cookies use `Secure`, `HttpOnly`, and
`SameSite=Lax`. Use `BENCH_BOLT_ENV=development` for loopback HTTP only.
Production hosting and full workflow acceptance remain future work.
