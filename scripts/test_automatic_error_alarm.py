"""Verify that an actual error on the isolated PITR writer triggers its test alarm."""

import argparse
import json
import math
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import boto3


def utc_now():
    return datetime.now(timezone.utc)


def wait_for(description, check, timeout):
    deadline = time.monotonic() + timeout
    while True:
        if result := check():
            return result
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Timed out waiting for {description}")
        time.sleep(6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drill-evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new file for the evidence output")

    drill = json.loads(args.drill_evidence.read_text(encoding="utf-8"))
    account, region = drill["accountId"], drill["region"]
    resources = drill["resources"]
    function_name = resources["writer"]
    if (drill["status"] != "Verified" or region not in {"us-east-1", "us-west-2"}
            or not function_name.startswith("update-leaderboard-pitr-")):
        raise RuntimeError("The input must describe a verified PITR drill")

    session = boto3.Session(region_name=region)
    if session.client("sts").get_caller_identity()["Account"] != account:
        raise RuntimeError("AWS account does not match the PITR evidence")

    lambdas = session.client("lambda")
    function = lambdas.get_function(FunctionName=function_name)
    config = function["Configuration"]
    mapping = lambdas.get_event_source_mapping(UUID=resources["mappingUuid"])
    variables = config["Environment"]["Variables"]
    if (function.get("Tags", {}).get("Purpose") != "PITR-drill"
            or config["Role"] != drill["role"]
            or variables["SCORES_TABLE"] != resources["scores"]
            or variables["LEADERBOARD_TABLE"] != resources["leaderboard"]
            or mapping["State"] != "Disabled"
            or mapping["FunctionArn"] != config["FunctionArn"]):
        raise RuntimeError("PITR writer is not in its expected isolated configuration")

    sns_topic = f"arn:aws:sns:{region}:{account}:game-leaderboard-update-leaderboard-alarms"
    subscriptions = session.client("sns").list_subscriptions_by_topic(TopicArn=sns_topic)
    emails = [
        sub for sub in subscriptions["Subscriptions"]
        if sub["Protocol"] == "email" and sub["SubscriptionArn"].startswith("arn:")
    ]
    if len(emails) != 1:
        raise RuntimeError("Expected one confirmed email subscription for the lab topic")

    started = utc_now()
    alarm_name = f"{function_name}-auto-errors-{started:%H%M%S}"
    cloudwatch = session.client("cloudwatch")
    dimensions = [{"Name": "FunctionName", "Value": function_name}]
    evidence = {
        "accountId": account,
        "region": region,
        "function": function_name,
        "functionRole": config["Role"],
        "streamMappingState": mapping["State"],
        "alarm": alarm_name,
        "startedAtUtc": started,
        "snsTopic": sns_topic,
        "criterion": {"namespace": "AWS/Lambda", "metric": "Errors", "statistic": "Sum",
                      "periodSeconds": 60, "threshold": 1, "evaluationPeriods": 1,
                      "datapointsToAlarm": 1, "treatMissingData": "notBreaching"},
    }

    def save():
        args.output.write_text(json.dumps(evidence, indent=2, default=str) + "\n",
                               encoding="utf-8")

    def alarm():
        return cloudwatch.describe_alarms(AlarmNames=[alarm_name])["MetricAlarms"][0]

    def history(item_type):
        return cloudwatch.describe_alarm_history(
            AlarmName=alarm_name, HistoryItemType=item_type, StartDate=started
        )["AlarmHistoryItems"]

    def invoke(payload):
        result = lambdas.invoke(FunctionName=function_name, InvocationType="RequestResponse",
                                Payload=json.dumps(payload).encode())
        return result.get("FunctionError"), json.load(result["Payload"])

    print(f"Setting up isolated alarm {alarm_name}", flush=True)
    cloudwatch.put_metric_alarm(
        AlarmName=alarm_name,
        AlarmDescription="Week 3 trial. Detect one genuine error on the isolated PITR writer.",
        Namespace="AWS/Lambda", MetricName="Errors", Dimensions=dimensions, Statistic="Sum",
        Period=60, EvaluationPeriods=1, DatapointsToAlarm=1, Threshold=1,
        ComparisonOperator="GreaterThanOrEqualToThreshold", TreatMissingData="notBreaching",
        AlarmActions=[sns_topic], Tags=[
            {"Key": key, "Value": function["Tags"][key]} for key in ("Project", "Owner")
        ],
    )
    try:
        wait_for("initial OK state", lambda: alarm()["StateValue"] == "OK", 150)
        evidence["stateBefore"] = "OK"
        invoked = utc_now()
        error, payload = invoke({"alarmDrill": True})
        if error != "Unhandled" or payload.get("errorType") != "KeyError":
            raise RuntimeError("Did not observe the expected Lambda invocation error")
        evidence["errorInvocation"] = {"sentAtUtc": invoked, "errorType": payload["errorType"],
                                       "functionError": error}
        save()
        print("Lambda returned Unhandled KeyError. Waiting for CloudWatch and SNS.", flush=True)

        def verify_error_alarm():
            state_change = next((
                event for event in history("StateUpdate")
                if event["Timestamp"] >= invoked
                and event["HistorySummary"] == "Alarm updated from OK to ALARM"
                and "Threshold Crossed" in event["HistoryData"]
            ), None)
            if state_change is None:
                return None
            action = next((
                event for event in history("Action")
                if event["Timestamp"] >= state_change["Timestamp"]
                and event["HistorySummary"] == f"Successfully executed action {sns_topic}"
            ), None)
            points = cloudwatch.get_metric_statistics(
                Namespace="AWS/Lambda", MetricName="Errors", Dimensions=dimensions,
                StartTime=invoked.replace(second=0, microsecond=0), EndTime=utc_now(),
                Period=60, Statistics=["Sum"],
            )["Datapoints"]
            point = next((point for point in points if point["Sum"] >= 1), None)
            if action and point:
                return state_change, action, point
            return None

        transition, sns_action, point = wait_for("genuine datapoint and SNS action", verify_error_alarm, 250)
        evidence.update({
            "stateDuring": "ALARM",
            "metric": point,
            "alarmTransition": transition,
            "snsAction": sns_action,
            "secondsToAlarm": round((transition["Timestamp"] - invoked).total_seconds(), 3),
        })
        save()
        print(f"CloudWatch alarmed in {evidence['secondsToAlarm']}s and executed the SNS action.", flush=True)

        next_minute = point["Timestamp"] + timedelta(minutes=1, seconds=1)
        time.sleep(max(0, math.ceil((next_minute - utc_now()).total_seconds())))
        error, _ = invoke({"Records": []})
        if error is not None:
            raise RuntimeError("The control invocation returned a Lambda error")
        evidence["controlInvocation"] = {"completedAtUtc": utc_now(), "result": "Success"}

        def verify_recovery():
            return next((
                event for event in history("StateUpdate")
                if event["Timestamp"] > transition["Timestamp"]
                and event["HistorySummary"] == "Alarm updated from ALARM to OK"
            ), None)

        evidence["recoveryTransition"] = wait_for("automatic recovery to OK", verify_recovery, 200)
        evidence["stateAfter"] = "OK"
        evidence["status"] = "Verified"
        print("CloudWatch returned to OK.", flush=True)
    finally:
        try:
            cloudwatch.disable_alarm_actions(AlarmNames=[alarm_name])
            evidence["actionsEnabledAfterTest"] = alarm()["ActionsEnabled"]
        finally:
            evidence["finishedAtUtc"] = utc_now()
            save()


if __name__ == "__main__":
    main()
