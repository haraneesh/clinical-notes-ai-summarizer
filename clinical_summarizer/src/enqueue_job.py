import argparse
import json
import os

from celery_app import start_existing_job


def main() -> None:
    parser = argparse.ArgumentParser(description="Enqueue an existing job_id for Celery processing")
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--filename", required=True)
    parser.add_argument("--file", required=True, help="Absolute path to uploaded CCD/XML/TXT")
    args = parser.parse_args()

    if not os.path.exists(args.file):
        raise FileNotFoundError(f"File not found: {args.file}")

    with open(args.file, "r", encoding="utf-8", errors="ignore") as f:
        document_text = f.read()

    task_id = start_existing_job(args.job_id, args.filename, document_text)

    # Always print JSON to stdout for Next.js to parse.
    print(json.dumps({"task_id": task_id or ""}))


if __name__ == "__main__":
    main()
