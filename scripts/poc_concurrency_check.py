"""Verify that concurrent POC transfers cannot exceed the limit."""

import os
import uuid
from concurrent.futures import ThreadPoolExecutor

from utils.poc_database import (
    PocDatabase,
    PocTransferLimitError,
)


def main() -> None:
    database_url = os.environ.get("NEON_DATABASE_URL", "").strip()
    if not database_url:
        raise SystemExit("Set NEON_DATABASE_URL before running the concurrency check.")

    subject = f"poc-concurrency-{uuid.uuid4()}"
    team_name = f"POC Team {uuid.uuid4()}"
    database = PocDatabase(database_url)
    database.create_team(subject, team_name)

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(
                    PocDatabase(database_url).save_transfer,
                    subject,
                    "player-out",
                    player_in_id,
                )
                for player_in_id in ("player-in-a", "player-in-b")
            ]

        successes = 0
        limit_errors = 0
        for future in futures:
            try:
                future.result()
                successes += 1
            except PocTransferLimitError:
                limit_errors += 1

        if successes != 1 or limit_errors != 1:
            raise SystemExit(
                "Concurrency check failed: expected one success and one "
                f"transfer-limit error, got {successes} success(es) and "
                f"{limit_errors} limit error(s)."
            )
        print("Concurrency check passed: exactly one transfer was saved.")
    finally:
        database.delete_subject(subject)


if __name__ == "__main__":
    main()
