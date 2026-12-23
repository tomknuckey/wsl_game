import unittest
from unittest.mock import MagicMock, Mock

from utils.poc_database import (
    PocDatabase,
    PocDatabaseError,
    PocTeamAlreadyExistsError,
    PocTransferLimitError,
)


def fake_database(cursor_results):
    connection = MagicMock()
    connection.__enter__.return_value = connection
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchone.side_effect = cursor_results
    connection_factory = Mock(return_value=connection)
    return PocDatabase(
        "postgresql://test",
        connection_factory=connection_factory,
    ), cursor


class PocDatabaseTests(unittest.TestCase):
    def test_create_team_uses_subject_as_the_account_key(self):
        database, cursor = fake_database([("team-id", "Chelsea Dagger")])

        team = database.create_team(
            "auth0|123",
            "Chelsea Dagger",
            email="player@example.com",
            display_name="Player",
        )

        self.assertEqual(team["team_id"], "team-id")
        insert_user_sql = cursor.execute.call_args_list[0].args[0]
        insert_team_sql = cursor.execute.call_args_list[1].args[0]
        self.assertIn("subject", insert_user_sql)
        self.assertIn("owner_subject", insert_team_sql)
        self.assertEqual(cursor.execute.call_args_list[0].args[1][0], "auth0|123")

    def test_create_team_rejects_a_second_team_name(self):
        database, _ = fake_database([("team-id", "First Team")])

        with self.assertRaises(PocTeamAlreadyExistsError):
            database.create_team("auth0|123", "Second Team")

    def test_save_transfer_locks_team_and_checks_the_limit(self):
        database, cursor = fake_database(
            [
                ("team-id",),
                (1,),
                (0,),
                ("transfer-id",),
            ]
        )

        transfer_id = database.save_transfer(
            "auth0|123",
            "player-out",
            "player-in",
        )

        self.assertEqual(transfer_id, "transfer-id")
        executed_sql = [call.args[0] for call in cursor.execute.call_args_list]
        self.assertIn("FOR UPDATE", executed_sql[0])
        self.assertIn("count(*)", executed_sql[2])
        self.assertIn("INSERT INTO poc_transfers", executed_sql[3])

    def test_save_transfer_rejects_a_reached_limit(self):
        database, _ = fake_database(
            [
                ("team-id",),
                (1,),
                (1,),
            ]
        )

        with self.assertRaises(PocTransferLimitError):
            database.save_transfer(
                "auth0|123",
                "player-out",
                "player-in",
            )

    def test_save_transfer_rejects_missing_team(self):
        database, _ = fake_database([None])

        with self.assertRaises(PocDatabaseError):
            database.save_transfer(
                "auth0|123",
                "player-out",
                "player-in",
            )

    def test_save_transfer_rejects_the_same_player(self):
        database, _ = fake_database([])

        with self.assertRaises(ValueError):
            database.save_transfer(
                "auth0|123",
                "player-out",
                "player-out",
            )


if __name__ == "__main__":
    unittest.main()
