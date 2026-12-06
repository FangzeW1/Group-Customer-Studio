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
python -m flask --app bench_bolt run --host 127.0.0.1
```

On Windows PowerShell, use `python -m venv .venv` and activate it with
`.venv\Scripts\Activate.ps1`. Open http://127.0.0.1:5000/ to see the landing page.
The app creates `instance/bench_bolt.sqlite` on first startup and reuses it on
subsequent runs. Use synthetic data only.

Run focused tests with `python -m pytest`. Keep the prototype on loopback.
Public deployment requires server-enforced coordinator permissions.
