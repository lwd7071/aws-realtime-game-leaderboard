"""Send timed batches of simulated DynamoDB score updates."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import random
import sys
import time
from uuid import uuid4

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from simulate_scores import positive_integer, positive_rate


def make_batches(args, run_id):
    batch_count = (args.updates + args.batch_size - 1) // args.batch_size
    probes = {
        int((index + 0.5) * batch_count / args.samples): index
        for index in range(args.samples)
    }
    background_players = args.players - args.samples
    background = 0
    for group in range(batch_count):
        batch = []
        for index in range(min(args.batch_size, args.updates - group * args.batch_size)):
            probe = probes.get(group) if index == 0 else None
            if probe is None:
                player = background % background_players + 1
                background += 1
                score = random.randrange(10_001)
                update_id = f"load-w{args.week}-bg-{run_id}-{background}"
            else:
                player = background_players + probe + 1
                score = args.probe_score + probe
                update_id = f"load-w{args.week}-probe-{run_id}-{probe + 1}"
            batch.append({
                "playerId": f"{args.player_prefix}-{player:04d}",
                "playerName": f"Simulated Player {player:04d}",
                "score": score,
                "updateId": update_id,
                "probe": probe is not None,
            })
        yield batch


def send_batch(db, table, token, batch, deadline):
    if time.monotonic() >= deadline:
        return [{**row, "status": "not-sent"} for row in batch]
    sent = time.time_ns() // 1_000_000
    actions = []
    for row in batch:
        actions.append({"Update": {
            "TableName": table,
            "Key": {"playerId": {"S": row["playerId"]}},
            "UpdateExpression": "SET playerName = if_not_exists(playerName, :name), #s = :s, updatedAt = :at, updateId = :id",
            "ConditionExpression": "attribute_not_exists(updatedAt) OR updatedAt <= :at",
            "ExpressionAttributeNames": {"#s": "score"},
            "ExpressionAttributeValues": {
                ":name": {"S": row["playerName"]}, ":s": {"N": str(row["score"])},
                ":at": {"N": str(sent)}, ":id": {"S": row["updateId"]},
            },
        }})
    try:
        db.transact_write_items(TransactItems=actions, ClientRequestToken=token)
    except ClientError as error:
        code = error.response["Error"]["Code"]
    except BotoCoreError as error:
        code = type(error).__name__
    else:
        within = time.monotonic() <= deadline
        acknowledged = time.time_ns() // 1_000_000
        return [{
            **row, "status": "ok", "writeStartedAtMs": sent,
            "writeAcknowledgedAtMs": acknowledged, "acknowledgedWithinWindow": within,
        } for row in batch]
    return [{**row, "status": "failed", "code": code, "writeStartedAtMs": sent}
            for row in batch]


def run(db, args, account):
    run_id = uuid4().hex[:12]
    batches = list(make_batches(args, run_id))
    started_at = datetime.now(timezone.utc)
    start = time.monotonic()
    deadline = start + args.window
    print(f"Started run {run_id} at {started_at.isoformat()}", file=sys.stderr, flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = []
        send_window = args.window - args.tail
        for index, batch in enumerate(batches):
            scheduled = start + index * send_window / len(batches)
            time.sleep(max(0, scheduled - time.monotonic()))
            futures.append(pool.submit(send_batch, db, args.table, f"{run_id}-{index}", batch, deadline))
    rows = [row for future in futures for row in future.result()]
    successes = [row for row in rows if row["status"] == "ok"]
    errors = Counter(row["code"] for row in rows if row["status"] == "failed")
    not_sent = sum(row["status"] == "not-sent" for row in rows)
    within = sum(row["acknowledgedWithinWindow"] for row in successes)
    per_minute = Counter((row["writeAcknowledgedAtMs"] // 60_000) * 60_000 for row in successes)
    return {
        "week": args.week, "runId": run_id, "accountId": account, "region": args.region,
        "table": args.table, "method": "TransactWriteItems", "playerPrefix": args.player_prefix,
        "startedAtUtc": started_at.isoformat(), "endedAtUtc": datetime.now(timezone.utc).isoformat(),
        "elapsedSeconds": round(time.monotonic() - start, 3), "windowSeconds": args.window,
        "sendScheduleSeconds": send_window, "configuredPlayers": args.players,
        "transactionsScheduled": len(batches), "updatesPerTransaction": args.batch_size,
        "scheduled": len(rows), "attempted": len(rows) - not_sent, "notSent": not_sent,
        "successful": len(successes), "successfulWithinWindow": within,
        "successfulAfterWindow": len(successes) - within, "errorsByCode": dict(errors),
        "failed": sum(errors.values()), "configuredSamples": args.samples,
        "playersWithSuccessfulWrites": len({row["playerId"] for row in successes}),
        "successfulByUtcMinuteMs": dict(sorted(per_minute.items())),
        "probes": [row for row in rows if row["probe"]],
    }


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--week", type=int, choices=(3, 4), default=3)
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--table", default="Scores")
    parser.add_argument("--account", required=True, help="expected Learner Lab account")
    parser.add_argument("--player-prefix", required=True)
    parser.add_argument("--players", type=positive_integer, default=1000)
    parser.add_argument("--updates", type=positive_integer, default=1100)
    parser.add_argument("--batch-size", type=positive_integer, default=10)
    parser.add_argument("--workers", type=positive_integer, default=24)
    parser.add_argument("--window", type=positive_rate, default=60)
    parser.add_argument("--tail", type=float, default=2, help="seconds reserved for final acknowledgments")
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--probe-score", type=positive_integer, required=True)
    parser.add_argument("--output", type=argparse.FileType("x", encoding="utf-8"))
    args = parser.parse_args(argv)
    batch_count = (args.updates + args.batch_size - 1) // args.batch_size
    if not 0 <= args.tail < args.window:
        parser.error("--tail must be nonnegative and smaller than --window")
    if not 0 <= args.samples <= batch_count or args.players - args.samples < args.batch_size:
        parser.error("use at most one sample per transaction and keep a full batch of background players")
    if args.batch_size > 100 or args.updates < args.players:
        parser.error("use at most 100 updates per transaction and at least one update per player")
    if not args.player_prefix.strip() or args.probe_score <= 10_000:
        parser.error("use a nonempty player prefix and a probe score above 10000")
    return args


def main():
    args = parse_args()
    session = boto3.Session(region_name=args.region)
    account = session.client("sts").get_caller_identity()["Account"]
    if account != args.account:
        raise SystemExit(f"Unexpected AWS account {account}")
    db = session.client("dynamodb", config=Config(
        max_pool_connections=args.workers, retries={"mode": "standard", "total_max_attempts": 3},
        connect_timeout=3, read_timeout=6,
    ))
    report = run(db, args, account)
    output = args.output or sys.stdout
    print(json.dumps(report, indent=2), file=output)
    return int(bool(report["failed"] or report["notSent"]))


if __name__ == "__main__":
    raise SystemExit(main())
