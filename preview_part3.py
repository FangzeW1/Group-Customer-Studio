"""Run the Part 3 pages locally with synthetic records and temporary credentials."""

import argparse
import secrets
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5055)
    parser.add_argument(
        "--database", type=Path,
        default=Path(__file__).resolve().parent / "instance" / "part3-preview.sqlite",
    )
    args = parser.parse_args()
    print("Starting the Part 3 preview: loading Flask and Python packages...", flush=True)
    try:
        from werkzeug.security import generate_password_hash

        from bench_bolt import create_app
        from bench_bolt.inquiries import create_inquiry, list_inquiries, update_status
    except ModuleNotFoundError as error:
        parser.exit(
            1,
            f"Missing Python package: {error.name}.\n"
            "Install dependencies with this Python environment: python -m pip install -r requirements.txt\n",
        )
    print("Preparing the synthetic preview database...", flush=True)
    password = secrets.token_urlsafe(18)
    app = create_app({
        "AUTH_ENV": "development",
        "DATABASE": args.database.resolve(),
        "SECRET_KEY": secrets.token_urlsafe(32),
        "COORDINATOR_USERNAME": "preview-coordinator",
        "COORDINATOR_PASSWORD_HASH": generate_password_hash(password, method="scrypt"),
    })
    with app.app_context():
        if not list_inquiries():
            create_inquiry(
                rider_label="Synthetic Rider A", bike_type="city",
                problem_description="The rear brake squeaks when stopping.",
                preferred_day="Monday afternoon",
            )
            accepted = create_inquiry(
                rider_label="Synthetic Rider B", bike_type="road",
                problem_description="The chain skips when shifting uphill.",
            )
            update_status(accepted["id"], "Accepted")
    print("\nSynthetic local preview. Credentials change each time you start it.", flush=True)
    print(f"Open: http://127.0.0.1:{args.port}/", flush=True)
    print(f"Username: preview-coordinator\nPassword: {password}", flush=True)
    print(f"Persistent preview database: {args.database.resolve()}\n", flush=True)
    app.run(host="127.0.0.1", port=args.port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
