"""Exercise the three Lambda alarm actions and record CloudWatch/SNS evidence."""

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import monotonic, sleep

import boto3


METRICS = ("Errors", "Throttles", "IteratorAge")
SNS_METRICS = ("NumberOfMessagesPublished", "NumberOfNotificationsDelivered", "NumberOfNotificationsFailed")


def now():
    return datetime.now(timezone.utc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("account_id")
    parser.add_argument("--region", choices=("us-east-1", "us-west-2"), default="us-east-1")
    parser.add_argument("--function", default="update-leaderboard")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output file to avoid sending duplicate test emails.")

    session = boto3.Session(region_name=args.region)
    if session.client("sts").get_caller_identity()["Account"] != args.account_id:
        parser.error("The current credentials do not match the expected account.")
    cloudwatch = session.client("cloudwatch")
    sns = session.client("sns")
    topic_name = f"game-leaderboard-{args.function}-alarms"
    topic_arn = f"arn:aws:sns:{args.region}:{args.account_id}:{topic_name}"
    names = [f"{topic_name}-{metric}" for metric in METRICS]
    existing = cloudwatch.describe_alarms(AlarmNames=names)["MetricAlarms"]
    alarms = {alarm["AlarmName"]: alarm for alarm in existing}
    if set(alarms) != set(names):
        parser.error("Expected all three Lambda alarms on this account.")
    if any(
        alarm["StateValue"] == "ALARM"
        or alarm["AlarmActions"] != [topic_arn]
        or not alarm["ActionsEnabled"]
        for alarm in alarms.values()
    ):
        parser.error("An alarm is already active or its action differs from the expected SNS topic.")
    subscriptions = [
        sub for page in sns.get_paginator("list_subscriptions_by_topic").paginate(TopicArn=topic_arn)
        for sub in page["Subscriptions"]
    ]
    if len(subscriptions) != 1 or subscriptions[0]["Protocol"] != "email" or not subscriptions[0]["SubscriptionArn"].startswith(topic_arn + ":"):
        parser.error("Expected exactly one confirmed email subscription for this test.")

    started = now()
    marker = f"[TEST] Week 3 SNS delivery {started:%Y%m%dT%H%M%SZ}"
    evidence = {
        "accountId": args.account_id, "region": args.region, "topicArn": topic_arn,
        "mode": "SetAlarmState", "testReason": marker, "startedAtUtc": started,
        "confirmedEmailSubscriptions": 1, "alarms": {},
    }

    def save():
        args.output.write_text(json.dumps(evidence, indent=2, default=str) + "\n", encoding="utf-8")

    save()
    for metric, name in zip(METRICS, names):
        observed = cloudwatch.describe_alarms(AlarmNames=[name])["MetricAlarms"][0]
        if observed["StateValue"] == "ALARM":
            raise RuntimeError(f"{name} changed to ALARM before the test. Inspect the existing incident.")
        sent_at = now()
        result = cloudwatch.set_alarm_state(AlarmName=name, StateValue="ALARM", StateReason=marker)
        evidence["alarms"][metric] = {
            "alarmName": name, "stateBefore": observed["StateValue"], "requestedAtUtc": sent_at,
            "setAlarmRequestId": result["ResponseMetadata"]["RequestId"],
        }
        save()

    deadline = monotonic() + 220
    period_start = started.replace(second=0, microsecond=0)
    while monotonic() < deadline:
        for test in evidence["alarms"].values():
            entries = cloudwatch.describe_alarm_history(
                AlarmName=test["alarmName"], StartDate=test["requestedAtUtc"] - timedelta(seconds=1),
            )["AlarmHistoryItems"]
            for entry in entries:
                summary = entry["HistorySummary"]
                data = entry.get("HistoryData", "")
                kind = entry["HistoryItemType"]
                if kind == "StateUpdate" and marker in data and '"ALARM"' in data:
                    test["stateUpdate"] = entry
                if kind == "Action" and topic_arn in summary + data and "Successfully executed action" in summary:
                    test["snsAction"] = entry

        evidence["snsMetrics"] = {}
        for metric in SNS_METRICS:
            points = cloudwatch.get_metric_statistics(
                Namespace="AWS/SNS", MetricName=metric,
                Dimensions=[{"Name": "TopicName", "Value": topic_name}],
                StartTime=period_start, EndTime=now(), Period=60, Statistics=["Sum"],
            )["Datapoints"]
            evidence["snsMetrics"][metric] = sorted(points, key=lambda item: item["Timestamp"])
        observed_states = cloudwatch.describe_alarms(AlarmNames=names)["MetricAlarms"]
        for observed in observed_states:
            evidence["alarms"][observed["MetricName"]]["stateAfter"] = observed["StateValue"]
        evidence["checkedAtUtc"] = now()
        save()
        delivered = sum(dp["Sum"] for dp in evidence["snsMetrics"]["NumberOfNotificationsDelivered"])
        if delivered >= 3 and all({"stateUpdate", "snsAction"} <= test.keys() for test in evidence["alarms"].values()):
            print(f"Verified {len(names)} successful CloudWatch actions and {delivered:g} SNS deliveries.")
            return
        sleep(10)
    raise TimeoutError("Evidence was saved, but not all alarm actions and delivery metrics were observed.")


if __name__ == "__main__":
    main()
