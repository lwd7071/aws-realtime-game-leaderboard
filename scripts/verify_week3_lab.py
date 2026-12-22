"""Collect current Week 3 checks on Đông's AWS Learner Lab without changing resources."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import boto3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drill_evidence", type=Path)
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()

    drill = json.loads(args.drill_evidence.read_text(encoding="utf-8"))
    region = drill["region"]
    if drill["status"] != "Verified" or region not in {"us-east-1", "us-west-2"}:
        parser.error("Expected verified PITR drill evidence in a permitted region")

    session = boto3.Session(region_name=region)
    account = session.client("sts").get_caller_identity()["Account"]
    if account != drill["accountId"]:
        parser.error("This CloudShell account does not match the PITR evidence")

    output = args.output_directory
    files = [
        "09-live-scores-pitr.json",
        "10-live-alarms-sns.json",
        "11-live-pitr-inventory.json",
    ]
    if any((output / name).exists() for name in files):
        parser.error("Choose an output directory without existing checks")

    checked = datetime.now(timezone.utc).isoformat()
    metadata = {"accountId": account, "region": region, "checkedAtUtc": checked}
    lambdas = session.client("lambda")
    dynamodb = session.client("dynamodb")
    source = dynamodb.describe_table(TableName="Scores")["Table"]
    source_mapping = lambdas.get_event_source_mapping(
        UUID=drill["sourceMappingBefore"]["UUID"]
    )
    if source_mapping["EventSourceArn"] != source["LatestStreamArn"]:
        parser.error("The recorded source mapping is not on the current Scores stream")

    def function(name):
        config = lambdas.get_function_configuration(FunctionName=name)
        concurrency = lambdas.get_function_concurrency(FunctionName=name)
        return {
            "name": name, "state": config["State"], "role": config["Role"],
            "reservedConcurrency": concurrency.get("ReservedConcurrentExecutions"),
        }

    def mapping(config):
        return {key: config[key] for key in (
            "UUID", "State", "BatchSize", "ParallelizationFactor",
            "EventSourceArn", "FunctionArn",
        )}

    writer = "update-leaderboard"
    results = [{
        **metadata,
        "scores": {"status": source["TableStatus"], "stream": source["StreamSpecification"]},
        "mapping": mapping(source_mapping),
        "writer": function(writer),
        "pitr": dynamodb.describe_continuous_backups(
            TableName="Scores"
        )["ContinuousBackupsDescription"]["PointInTimeRecoveryDescription"],
    }]

    topic = f"arn:aws:sns:{region}:{account}:game-leaderboard-update-leaderboard-alarms"
    sns = session.client("sns")
    confirmed = sum(
        sub["Protocol"] == "email" and sub["SubscriptionArn"].startswith("arn:")
        for page in sns.get_paginator("list_subscriptions_by_topic").paginate(TopicArn=topic)
        for sub in page["Subscriptions"]
    )
    alarm_names = [
        f"game-leaderboard-update-leaderboard-alarms-{metric}"
        for metric in ("Errors", "Throttles", "IteratorAge")
    ]
    alarms = session.client("cloudwatch").describe_alarms(AlarmNames=alarm_names)["MetricAlarms"]
    fields = ("AlarmName", "MetricName", "Namespace", "Dimensions", "Statistic", "Period",
              "Threshold", "ComparisonOperator", "EvaluationPeriods", "DatapointsToAlarm",
              "TreatMissingData", "StateValue", "ActionsEnabled", "AlarmActions")
    results.append({
        **metadata, "topic": topic, "confirmedEmailSubscriptions": confirmed,
        "missingAlarms": sorted(set(alarm_names) - {alarm["AlarmName"] for alarm in alarms}),
        "alarms": [{key: alarm[key] for key in fields if key in alarm} for alarm in alarms],
    })

    trial = drill["resources"]
    trial_scores = dynamodb.describe_table(TableName=trial["scores"])["Table"]
    trial_board = dynamodb.describe_table(TableName=trial["leaderboard"])["Table"]
    trial_mapping = lambdas.get_event_source_mapping(UUID=trial["mappingUuid"])
    api = session.client("apigatewayv2").get_api(ApiId=trial["apiId"])
    if trial_mapping["EventSourceArn"] != trial_scores["LatestStreamArn"]:
        parser.error("The recorded recovery mapping is not on the restored Scores stream")
    results.append({
        **metadata,
        "tables": [
            {"name": table["TableName"], "status": table["TableStatus"]}
            for table in (trial_scores, trial_board)
        ],
        "functions": [function(trial[key]) for key in ("writer", "reader")],
        "api": {key: api[key] for key in ("ApiId", "Name", "ProtocolType")},
        "trialMapping": mapping(trial_mapping),
        "sourceMappingState": source_mapping["State"],
    })

    output.mkdir(parents=True, exist_ok=True)
    for filename, result in zip(files, results):
        with (output / filename).open("x", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2, default=str)
            handle.write("\n")
        print(output / filename)


if __name__ == "__main__":
    main()
