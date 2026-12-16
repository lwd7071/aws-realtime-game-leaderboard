import argparse
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
import json
import math
import random
import time
from uuid import uuid4

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError


def positive_integer(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def positive_rate(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("must be a finite positive number")
    return number


def write_score(client, table_name, player_id, player_number, update_id):
    try:
        client.update_item(
            TableName=table_name,
            Key={"playerId": {"S": player_id}},
            UpdateExpression=(
                "SET playerName = :name, #score = :score, "
                "updatedAt = :updated, updateId = :id"
            ),
            ExpressionAttributeNames={"#score": "score"},
            ExpressionAttributeValues={
                ":name": {"S": f"Simulated Player {player_number:04d}"},
                ":score": {"N": str(random.randint(0, 10_000))},
                ":updated": {"N": str(time.time_ns() // 1_000_000)},
                ":id": {"S": update_id},
            },
        )
    except ClientError as error:
        return error.response["Error"]["Code"]
    except BotoCoreError as error:
        return type(error).__name__
    return None


def simulate_scores(client, *, table_name, players, updates, rate, player_prefix, workers):
    run_id = uuid4().hex
    started_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    start = time.monotonic()
    next_send = start
    interval = 1 / rate
    successful_players = set()
    succeeded = 0
    errors = Counter()
    pending = {}

    def record_completed(futures):
        nonlocal succeeded
        for future in futures:
            player_id = pending.pop(future)
            error_code = future.result()
            if error_code is None:
                succeeded += 1
                successful_players.add(player_id)
            else:
                errors[error_code] += 1

    with ThreadPoolExecutor(max_workers=workers) as executor:
        for update_number in range(1, updates + 1):
            player_number = (update_number - 1) % players + 1
            if player_number == 1:
                # Finish the previous round before writing to any player again.
                record_completed(list(pending))
            elif len(pending) == workers:
                completed, _ = wait(pending, return_when=FIRST_COMPLETED)
                record_completed(completed)

            remaining = next_send - time.monotonic()
            if remaining > 0:
                time.sleep(remaining)
            next_send = time.monotonic() + interval

            player_id = f"{player_prefix}-{player_number:04d}"
            future = executor.submit(
                write_score, client, table_name, player_id, player_number, f"{run_id}-{update_number}"
            )
            pending[future] = player_id
        record_completed(list(pending))

    elapsed = time.monotonic() - start
    return {
        "runId": run_id,
        "startedAtUtc": started_at,
        "playerPrefix": player_prefix,
        "configuredPlayers": players,
        "playersWithSuccessfulUpdates": len(successful_players),
        "targetUpdatesPerSecond": rate,
        "workers": workers,
        "attempted": updates,
        "succeeded": succeeded,
        "failed": updates - succeeded,
        "errorsByCode": dict(errors),
        "elapsedSeconds": round(elapsed, 3),
        "successfulUpdatesPerSecond": round(succeeded / elapsed, 3) if elapsed else 0,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Send simulated scores to DynamoDB.")
    parser.add_argument("--table", default="Scores", help="DynamoDB table name")
    parser.add_argument("--region", default="us-east-1", help="AWS region")
    parser.add_argument("--players", type=positive_integer, default=1000)
    parser.add_argument("--updates", type=positive_integer, help="defaults to --players")
    parser.add_argument("--rate", type=positive_rate, default=10.0, help="updates per second")
    parser.add_argument("--player-prefix", default="SIM", help="prefix for simulated player IDs")
    parser.add_argument("--workers", type=positive_integer, default=8, help="maximum concurrent writes")
    args = parser.parse_args(argv)
    if not args.player_prefix.strip():
        parser.error("--player-prefix cannot be empty")

    client = boto3.client(
        "dynamodb",
        region_name=args.region,
        config=Config(
            retries={"mode": "standard", "total_max_attempts": 3},
            max_pool_connections=args.workers,
        ),
    )
    summary = simulate_scores(
        client,
        table_name=args.table,
        players=args.players,
        updates=args.updates if args.updates is not None else args.players,
        rate=args.rate,
        player_prefix=args.player_prefix,
        workers=args.workers,
    )
    print(json.dumps({"table": args.table, "region": args.region, **summary}, indent=2))
    return int(summary["failed"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
