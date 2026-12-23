"""Small PostgreSQL proof-of-concept database helper."""

from collections.abc import Callable
from typing import Any

import psycopg


class PocDatabaseError(RuntimeError):
    """Raised when the proof-of-concept database cannot complete an action."""


class PocTransferLimitError(PocDatabaseError):
    """Raised when the proof-of-concept transfer limit has been reached."""


class PocTeamAlreadyExistsError(PocDatabaseError):
    """Raised when an account tries to create a second team."""


class PocDatabase:
    """Manage POC users, teams, and transactional transfer writes."""

    def __init__(
        self,
        database_url: str,
        connection_factory: Callable[[str], Any] = psycopg.connect,
    ) -> None:
        if not database_url.strip():
            raise ValueError("A PostgreSQL database URL is required.")
        self._database_url = database_url
        self._connection_factory = connection_factory

    def initialize_schema(self, schema_sql: str) -> None:
        try:
            with self._connection_factory(self._database_url) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(schema_sql)
        except psycopg.Error as error:
            raise PocDatabaseError(
                "Could not initialize the proof-of-concept database."
            ) from error

    def create_team(
        self,
        subject: str,
        team_name: str,
        email: str = "",
        display_name: str = "",
    ) -> dict[str, str]:
        subject = subject.strip()
        team_name = team_name.strip()
        if not subject or not team_name:
            raise ValueError("Account subject and team name are required.")

        try:
            with self._connection_factory(self._database_url) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO poc_users (subject, email, display_name)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (subject) DO UPDATE
                        SET email = EXCLUDED.email,
                            display_name = EXCLUDED.display_name
                        """,
                        (subject, email.strip(), display_name.strip()),
                    )
                    cursor.execute(
                        """
                        INSERT INTO poc_teams (owner_subject, team_name)
                        VALUES (%s, %s)
                        ON CONFLICT (owner_subject) DO NOTHING
                        """,
                        (subject, team_name),
                    )
                    cursor.execute(
                        """
                        SELECT team_id, team_name
                        FROM poc_teams
                        WHERE owner_subject = %s
                        """,
                        (subject,),
                    )
                    row = cursor.fetchone()
        except psycopg.Error as error:
            raise PocDatabaseError(
                "Could not create the proof-of-concept team."
            ) from error

        if row is None:
            raise PocDatabaseError("The proof-of-concept team was not created.")
        if str(row[1]) != team_name:
            raise PocTeamAlreadyExistsError(
                "This account already owns a proof-of-concept team."
            )
        return {"team_id": str(row[0]), "team_name": str(row[1])}

    def get_team(self, subject: str) -> dict[str, str] | None:
        try:
            with self._connection_factory(self._database_url) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT team_id, team_name
                        FROM poc_teams
                        WHERE owner_subject = %s
                        """,
                        (subject.strip(),),
                    )
                    row = cursor.fetchone()
        except psycopg.Error as error:
            raise PocDatabaseError(
                "Could not load the proof-of-concept team."
            ) from error

        if row is None:
            return None
        return {"team_id": str(row[0]), "team_name": str(row[1])}

    def save_transfer(
        self,
        subject: str,
        player_out_id: str,
        player_in_id: str,
    ) -> str:
        subject = subject.strip()
        player_out_id = player_out_id.strip()
        player_in_id = player_in_id.strip()
        if not subject:
            raise ValueError("Account subject is required.")
        if not player_out_id or not player_in_id:
            raise ValueError("Both player IDs are required.")
        if player_out_id == player_in_id:
            raise ValueError("The outgoing and incoming player IDs must differ.")

        try:
            with self._connection_factory(self._database_url) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT team_id
                        FROM poc_teams
                        WHERE owner_subject = %s
                        FOR UPDATE
                        """,
                        (subject,),
                    )
                    team_row = cursor.fetchone()
                    if team_row is None:
                        raise PocDatabaseError(
                            "The signed-in account does not own a proof-of-concept team."
                        )

                    cursor.execute(
                        """
                        SELECT max_transfers_per_team
                        FROM poc_transfer_rules
                        WHERE rule_id = 'poc-rule'
                        """
                    )
                    rule_row = cursor.fetchone()
                    if rule_row is None:
                        raise PocDatabaseError(
                            "The proof-of-concept transfer rule is missing."
                        )

                    cursor.execute(
                        """
                        SELECT count(*)
                        FROM poc_transfers
                        WHERE team_id = %s
                        """,
                        (team_row[0],),
                    )
                    count_row = cursor.fetchone()
                    if count_row is None:
                        raise PocDatabaseError(
                            "Could not count proof-of-concept transfers."
                        )

                    if int(count_row[0]) >= int(rule_row[0]):
                        raise PocTransferLimitError(
                            "The proof-of-concept transfer limit has been reached."
                        )

                    cursor.execute(
                        """
                        INSERT INTO poc_transfers (
                            team_id,
                            player_out_id,
                            player_in_id
                        )
                        VALUES (%s, %s, %s)
                        RETURNING transfer_id
                        """,
                        (team_row[0], player_out_id, player_in_id),
                    )
                    transfer_row = cursor.fetchone()
                    if transfer_row is None:
                        raise PocDatabaseError(
                            "The proof-of-concept transfer was not created."
                        )
        except psycopg.Error as error:
            raise PocDatabaseError(
                "Could not save the proof-of-concept transfer."
            ) from error

        return str(transfer_row[0])

    def list_transfers(self, subject: str) -> list[dict[str, str]]:
        try:
            with self._connection_factory(self._database_url) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT
                            transfer_id,
                            player_out_id,
                            player_in_id,
                            submitted_at
                        FROM poc_transfers
                        WHERE team_id = (
                            SELECT team_id
                            FROM poc_teams
                            WHERE owner_subject = %s
                        )
                        ORDER BY submitted_at
                        """,
                        (subject.strip(),),
                    )
                    rows = cursor.fetchall()
        except psycopg.Error as error:
            raise PocDatabaseError(
                "Could not load proof-of-concept transfers."
            ) from error

        return [
            {
                "transfer_id": str(row[0]),
                "player_out_id": str(row[1]),
                "player_in_id": str(row[2]),
                "submitted_at": str(row[3]),
            }
            for row in rows
        ]

    def delete_subject(self, subject: str) -> None:
        try:
            with self._connection_factory(self._database_url) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM poc_users WHERE subject = %s",
                        (subject.strip(),),
                    )
        except psycopg.Error as error:
            raise PocDatabaseError(
                "Could not delete the proof-of-concept account."
            ) from error
