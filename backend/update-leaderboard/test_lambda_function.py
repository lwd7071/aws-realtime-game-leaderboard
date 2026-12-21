import importlib.util
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call, patch


def score(player_id, points, update_id=None):
    return {"playerId": player_id, "score": points, "updateId": update_id}


class UpdateLeaderboardTests(unittest.TestCase):
    def setUp(self):
        self.scores = Mock()
        self.leaderboard = Mock()
        dynamodb = Mock()
        dynamodb.Table.side_effect = {
            "Scores": self.scores,
            "Leaderboard": self.leaderboard,
        }.__getitem__
        boto3 = SimpleNamespace(resource=Mock(return_value=dynamodb))
        function_path = Path(__file__).with_name("lambda_function.py")
        spec = importlib.util.spec_from_file_location("update_leaderboard_test_target", function_path)
        self.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"boto3": boto3}), patch.dict(
            "os.environ", {"SCORES_TABLE": "Scores", "LEADERBOARD_TABLE": "Leaderboard"}
        ):
            spec.loader.exec_module(self.module)

    def run_batch(self, event):
        output = io.StringIO()
        with redirect_stdout(output):
            self.module.lambda_handler(event, SimpleNamespace(aws_request_id="test-request"))
        return (
            self.leaderboard.put_item.call_args.kwargs["Item"],
            json.loads(output.getvalue()),
        )

    def test_reads_all_pages_before_selecting_top_ten(self):
        cursor = {"playerId": "p10"}
        self.scores.scan.side_effect = [
            {"Items": [score(f"p{i:02}", i) for i in range(1, 11)], "LastEvaluatedKey": cursor},
            {"Items": [score("winner", 100, "new-winner")]},
        ]
        item, batch = self.run_batch({"Records": [{"eventName": "INSERT"}]})
        self.assertEqual(self.scores.scan.call_args_list, [
            call(ConsistentRead=True),
            call(ConsistentRead=True, ExclusiveStartKey=cursor),
        ])
        self.assertEqual(item["leaderboardId"], "GLOBAL")
        self.assertEqual([p["playerId"] for p in item["topPlayers"]],
                         ["winner", "p10", "p09", "p08", "p07", "p06", "p05", "p04", "p03", "p02"])
        self.assertEqual(batch["generatedAt"], item["generatedAt"])
        self.assertEqual(batch["topUpdateIds"], ["new-winner"])

    def test_tie_at_tenth_place_uses_ascending_player_id(self):
        self.scores.scan.return_value = {"Items": [
            score("z-tied", 70),
            *[score(f"p{i}", 100 + i) for i in range(9)],
            score("a-tied", 70),
        ]}
        item, batch = self.run_batch({"Records": [{"eventName": "INSERT"}]})
        self.assertEqual(len(item["topPlayers"]), 10)
        self.assertEqual(item["topPlayers"][-1]["rank"], 10)
        self.assertEqual(item["topPlayers"][-1]["playerId"], "a-tied")
        self.assertNotIn("z-tied", [player["playerId"] for player in item["topPlayers"]])
        self.assertEqual(batch["topUpdateIds"], [])

    def test_stale_record_replayed_after_score_change_keeps_current_score(self):
        event = {"Records": [{
            "eventID": "same-event",
            "eventName": "MODIFY",
            "dynamodb": {"NewImage": {"score": {"N": "270"}, "updateId": {"S": "old"}}},
        }]}
        self.scores.scan.side_effect = [
            {"Items": [score("p1", 270, "old")]},
            {"Items": [score("p1", 145, "new")]},
            {"Items": [score("p1", 145, "new")]},
        ]
        first, _ = self.run_batch(event)
        self.assertEqual(first["topPlayers"][0]["updateId"], "old")
        for _ in range(2):
            item, batch = self.run_batch(event)
            result = item["topPlayers"][0]
            self.assertEqual((result["score"], result["updateId"]), (145, "new"))
            self.assertEqual(batch["topUpdateIds"], ["new"])
            self.assertEqual(batch["eventCounts"], {"MODIFY": 1})
            self.assertEqual(batch["requestId"], "test-request")
            self.assertEqual(batch["status"], "updated")


if __name__ == "__main__":
    unittest.main()
