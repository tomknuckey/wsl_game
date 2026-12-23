"""Initialize the proof-of-concept Neon database."""

import os
from pathlib import Path

from utils.poc_database import PocDatabase


SCHEMA_PATH = Path(__file__).resolve().parents[1] / "database" / "poc_schema.sql"


def main() -> None:
    database_url = os.environ.get("NEON_DATABASE_URL", "").strip()
    if not database_url:
        raise SystemExit("Set NEON_DATABASE_URL before initializing the POC database.")

    PocDatabase(database_url).initialize_schema(SCHEMA_PATH.read_text(encoding="utf-8"))
    print("Proof-of-concept database initialized.")


if __name__ == "__main__":
    main()
