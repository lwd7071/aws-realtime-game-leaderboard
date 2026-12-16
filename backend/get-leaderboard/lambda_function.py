import json
import logging
import os

import boto3
from botocore.exceptions import BotoCoreError, ClientError


logger = logging.getLogger(__name__)
leaderboard = boto3.resource("dynamodb").Table(
    os.environ.get("LEADERBOARD_TABLE", "Leaderboard")
)


def json_response(status_code, payload):
    return {
        "statusCode": status_code,
        "headers": {
            "content-type": "application/json; charset=utf-8",
            "cache-control": "no-store",
        },
        "body": json.dumps(payload, ensure_ascii=False),
    }


def lambda_handler(event, context):
    try:
        response = leaderboard.get_item(
            Key={"leaderboardId": "GLOBAL"}, ConsistentRead=True
        )
        item = response.get("Item", {})
        generated_at = item.get("generatedAt")

        # Boto3 returns DynamoDB Numbers as Decimal. These fields are integers.
        top_players = [
            {
                "rank": int(player["rank"]),
                "playerId": player["playerId"],
                "playerName": player["playerName"],
                "score": int(player["score"]),
                "updatedAt": (
                    int(player["updatedAt"]) if player.get("updatedAt") is not None else None
                ),
                "updateId": player["updateId"],
            }
            for player in item.get("topPlayers", [])[:10]
        ]
        return json_response(
            200,
            {
                "topPlayers": top_players,
                "generatedAt": int(generated_at) if generated_at is not None else None,
            },
        )
    except (BotoCoreError, ClientError, KeyError, TypeError, ValueError):
        logger.exception("Unable to read the GLOBAL leaderboard")
        return json_response(500, {"message": "Unable to read leaderboard"})
