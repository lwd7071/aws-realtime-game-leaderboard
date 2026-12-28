"""Build the CloudWatch dashboard for one load run or export its metric data."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys

import boto3

CUSTOM = "GameLeaderboard/Week3"


def metric_definitions(run_id, reader, writer, namespace=CUSTOM):
    definitions = [
        ("writes", namespace, "SuccessfulWrites", "RunId", run_id, "Sum"),
        ("latency", namespace, "WebsiteLatency", "RunId", run_id, "p95"),
        ("samples", namespace, "WebsiteLatency", "RunId", run_id, "SampleCount"),
        ("freshness", namespace, "Top10Freshness", "RunId", run_id, "Maximum"),
        ("iterator", "AWS/Lambda", "IteratorAge", "FunctionName", writer, "Maximum"),
    ]
    for label, function in (("reader", reader), ("writer", writer)):
        for metric in ("Errors", "Throttles", "Invocations"):
            definitions.append((f"{label}_{metric.lower()}", "AWS/Lambda", metric,
                                "FunctionName", function, "Sum"))
    return definitions


def time_range(report, tail_seconds):
    start = datetime.fromisoformat(report["startedAtUtc"]).astimezone(timezone.utc)
    end = datetime.fromisoformat(report["endedAtUtc"]).astimezone(timezone.utc)
    start_minute = start.replace(second=0, microsecond=0)
    end_minute = (end + timedelta(seconds=tail_seconds)).replace(second=0, microsecond=0)
    return start_minute, end_minute + timedelta(minutes=1)


def dashboard(report, definitions, start, end):
    widgets = []
    panels = [
        ("Ghi thành công mỗi phút", {"writes"}),
        ("p95 đến website (ms)", {"latency"}),
        ("Số mẫu độ trễ", {"samples"}),
        ("Độ tươi Top 10, cực đại (ms)", {"freshness"}),
        ("IteratorAge, cực đại (ms)", {"iterator"}),
        ("Lambda Errors / Throttles / Invocations",
         {item[0] for item in definitions if item[1] == "AWS/Lambda" and item[0] != "iterator"}),
    ]
    for index, (title, names) in enumerate(panels):
        rows = [[namespace, metric, dimension, value, {"stat": stat, "label": key}]
                for key, namespace, metric, dimension, value, stat in definitions if key in names]
        widgets.append({
            "type": "metric", "x": 12 * (index % 2), "y": 6 * (index // 2),
            "width": 12, "height": 6,
            "properties": {"title": title, "metrics": rows, "view": "timeSeries",
                           "period": 60, "region": report["region"]},
        })
    return {
        "start": start.isoformat().replace("+00:00", "Z"),
        "end": end.isoformat().replace("+00:00", "Z"),
        "periodOverride": "inherit",
        "widgets": widgets,
    }


def export_data(cloudwatch, definitions, start, end, output):
    queries = []
    for key, namespace, metric, dimension, value, stat in definitions:
        queries.append({
            "Id": key,
            "MetricStat": {
                "Metric": {"Namespace": namespace, "MetricName": metric,
                           "Dimensions": [{"Name": dimension, "Value": value}]},
                "Period": 60, "Stat": stat,
            },
        })
    csv_output = csv.writer(output)
    csv_output.writerow(["metric", "timestampUtc", "value", "queryStatus"])
    paginator = cloudwatch.get_paginator("get_metric_data")
    for page in paginator.paginate(MetricDataQueries=queries, StartTime=start, EndTime=end,
                                  ScanBy="TimestampAscending"):
        for result in page["MetricDataResults"]:
            for point, value in zip(result["Timestamps"], result["Values"]):
                csv_output.writerow([result["Id"], point.astimezone(timezone.utc).isoformat(), value, result["StatusCode"]])
            if not result["Timestamps"]:
                csv_output.writerow([result["Id"], "", "", result["StatusCode"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--reader", required=True)
    parser.add_argument("--writer", required=True)
    parser.add_argument("--tail-seconds", type=int, default=30)
    parser.add_argument("--export-csv", action="store_true")
    args = parser.parse_args()
    if args.tail_seconds < 0:
        parser.error("--tail-seconds must be nonnegative")
    report = json.loads(args.report.read_text(encoding="utf-8"))
    definitions = metric_definitions(report["runId"], args.reader, args.writer,
                                     f"GameLeaderboard/Week{report.get('week', 3)}")
    start, end = time_range(report, args.tail_seconds)
    if args.export_csv:
        session = boto3.Session(region_name=report["region"])
        if session.client("sts").get_caller_identity()["Account"] != report["accountId"]:
            raise SystemExit("AWS account does not match the load report")
        export_data(session.client("cloudwatch"), definitions, start, end, sys.stdout)
    else:
        print(json.dumps(dashboard(report, definitions, start, end), indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
