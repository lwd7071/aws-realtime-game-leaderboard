import io
import json
from threading import Barrier
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import Mock, patch

from botocore.exceptions import ClientError, EndpointConnectionError

from simulate_scores import main, simulate_scores


class SimulateScoresTests(unittest.TestCase):
    def test_reaches_every_player_before_starting_second_round(self):
        table = Mock()
        with patch("simulate_scores.time.sleep"):
            result = simulate_scores(
                table, table_name="Scores", players=1000, updates=1001,
                rate=20, player_prefix="TEST", workers=1,
            )

        calls = [call.kwargs for call in table.update_item.call_args_list]
        self.assertEqual(len(calls), 1001)
        self.assertEqual(
            [call["Key"]["playerId"]["S"] for call in calls[:1000]],
            [f"TEST-{number:04d}" for number in range(1, 1001)],
        )
        self.assertEqual(calls[-1]["Key"], {"playerId": {"S": "TEST-0001"}})
        values = [call["ExpressionAttributeValues"] for call in calls]
        self.assertEqual(len({update[":id"]["S"] for update in values}), 1001)
        self.assertTrue(all(update[":updated"]["N"].isdigit() for update in values))
        self.assertTrue(all(0 <= int(update[":score"]["N"]) <= 10_000 for update in values))
        self.assertEqual(result["playersWithSuccessfulUpdates"], 1000)
        self.assertEqual((result["attempted"], result["succeeded"], result["failed"]), (1001, 1001, 0))

    def test_counts_only_acknowledged_writes(self):
        table = Mock()
        table.update_item.side_effect = [
            {"ResponseMetadata": {"RetryAttempts": 2}},
            ClientError({"Error": {"Code": "ThrottlingException"}}, "UpdateItem"),
            EndpointConnectionError(endpoint_url="https://example.invalid"),
            {},
        ]
        with patch("simulate_scores.time.sleep"):
            result = simulate_scores(
                table, table_name="Scores", players=4, updates=4,
                rate=20, player_prefix="TEST", workers=1,
            )

        self.assertEqual((result["attempted"], result["succeeded"], result["failed"]), (4, 2, 2))
        self.assertEqual(result["playersWithSuccessfulUpdates"], 2)
        self.assertEqual(result["errorsByCode"], {"ThrottlingException": 1, "EndpointConnectionError": 1})

    def test_pacing_does_not_catch_up_with_a_burst_after_slow_writes(self):
        now = 0.0
        send_times = []
        durations = iter([0.05, 0.9, 0.01, 0.01])

        def advance(seconds):
            nonlocal now
            now += seconds

        def write(**_):
            send_times.append(now)
            advance(next(durations))

        table = Mock()
        table.update_item.side_effect = write
        with (
            patch("simulate_scores.time.monotonic", side_effect=lambda: now),
            patch("simulate_scores.time.sleep", side_effect=advance),
        ):
            result = simulate_scores(
                table, table_name="Scores", players=4, updates=4,
                rate=4, player_prefix="TEST", workers=1,
            )

        self.assertEqual([round(at, 3) for at in send_times], [0.0, 0.25, 1.15, 1.4])
        self.assertEqual(result["targetUpdatesPerSecond"], 4)

    def test_overlaps_writes_for_distinct_players_and_finishes_round_before_repeating(self):
        first_round = Barrier(2)
        completed = set()

        def write(**args):
            update_number = int(args["ExpressionAttributeValues"][":id"]["S"].split("-")[-1])
            if update_number <= 2:
                first_round.wait(timeout=3)
                completed.add(update_number)
            else:
                self.assertEqual(completed, {1, 2})

        client = Mock()
        client.update_item.side_effect = write
        with patch("simulate_scores.time.sleep"):
            result = simulate_scores(
                client, table_name="Scores", players=2, updates=3,
                rate=20, player_prefix="TEST", workers=2,
            )
        self.assertEqual(result["succeeded"], 3)

    def test_cli_rejects_invalid_rates_before_connecting(self):
        with patch("simulate_scores.boto3.client") as connect, redirect_stderr(io.StringIO()):
            for rate in ("0", "-1", "nan", "inf"):
                with self.subTest(rate=rate), self.assertRaises(SystemExit) as error:
                    main(["--rate", rate])
                self.assertEqual(error.exception.code, 2)
            connect.assert_not_called()

    def test_cli_reports_failures_and_returns_nonzero(self):
        with (
            patch("simulate_scores.boto3.client") as connect,
            patch("simulate_scores.time.sleep"),
            redirect_stdout(io.StringIO()) as output,
        ):
            connect.return_value.update_item.side_effect = [
                {}, ClientError({"Error": {"Code": "AccessDeniedException"}}, "UpdateItem")
            ]
            status = main(["--players", "2", "--rate", "2.5", "--table", "TestScores", "--workers", "1"])

        self.assertEqual(status, 1)
        summary = json.loads(output.getvalue())
        self.assertEqual(summary["table"], "TestScores")
        self.assertEqual(summary["targetUpdatesPerSecond"], 2.5)
        self.assertEqual((summary["attempted"], summary["succeeded"], summary["failed"]), (2, 1, 1))
