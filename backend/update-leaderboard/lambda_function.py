import json
import os
from collections import Counter
from heapq import nsmallest
from time import perf_counter, time_ns

import boto3


TOP_N = 10
DYNAMODB = boto3.resource("dynamodb")
SCORES = DYNAMODB.Table(os.environ.get("SCORES_TABLE", "Scores"))
LEADERBOARD = DYNAMODB.Table(os.environ.get("LEADERBOARD_TABLE", "Leaderboard"))


def scan_scores():
    options = {"ConsistentRead": True}
    while True:
        page = SCORES.scan(**options)
        yield from page["Items"]

        last_key = page.get("LastEvaluatedKey")
        if not last_key:
            return
        options["ExclusiveStartKey"] = last_key


def lambda_handler(event, context):
    records = event["Records"]
    if not records:
        return

    started_at = perf_counter()
    batch_log = {
        "requestId": context.aws_request_id,
        "recordCount": len(records),
        "eventCounts": dict(Counter(record["eventName"] for record in records)),
    }
    try:
        # Rebuild from current scores so redelivered stream records never add points twice.
        players = nsmallest(
            TOP_N,
            scan_scores(),
            key=lambda player: (-int(player["score"]), player["playerId"]),
        )
        top_players = [
            {
                "rank": rank,
                "playerId": player["playerId"],
                "playerName": player.get("playerName"),
                "score": player["score"],
                "updatedAt": player.get("updatedAt"),
                "updateId": player.get("updateId"),
            }
            for rank, player in enumerate(players, start=1)
        ]
        generated_at = time_ns() // 1_000_000
        LEADERBOARD.put_item(
            Item={
                "leaderboardId": "GLOBAL",
                "topPlayers": top_players,
                "generatedAt": generated_at,
            }
        )
    except Exception as error:
        print(json.dumps({
            **batch_log,
            "status": "failed",
            "errorType": type(error).__name__,
            "durationMs": round((perf_counter() - started_at) * 1000, 2),
        }))
        raise

    print(json.dumps({
        **batch_log,
        "status": "updated",
        "topCount": len(top_players),
        "topUpdateIds": [
            player["updateId"] for player in top_players if player["updateId"] is not None
        ],
        "generatedAt": generated_at,
        "durationMs": round((perf_counter() - started_at) * 1000, 2),
    }))
