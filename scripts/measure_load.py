"""Join a grouped load report to browser samples and optionally publish metrics."""
import argparse
import csv
from datetime import datetime, timezone
import json
from math import ceil
from pathlib import Path

import boto3


def timestamp(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)


def read_samples(path):
    with path.open(encoding="utf-8", newline="") as source:
        return {row["updateId"]: row for row in csv.DictReader(source)}


def analyze(report, observations, timeout_ms):
    samples = []
    timeouts = 0
    invalid_clock = 0
    for probe in report["probes"]:
        if probe["status"] != "ok":
            continue
        observation = observations.get(probe["updateId"])
        started = probe["writeStartedAtMs"]
        if not observation:
            timeouts += 1
            continue
        observed = int(observation["observedAtMs"])
        latency = observed - started
        freshness = observed - int(observation["generatedAtMs"]) if observation["generatedAtMs"] else None
        if latency < 0 or (freshness is not None and freshness < 0):
            invalid_clock += 1
        elif latency > timeout_ms:
            timeouts += 1
        else:
            samples.append({
                "updateId": probe["updateId"], "writeStartedAtMs": started,
                "observedAtMs": observed, "latencyMs": latency, "freshnessMs": freshness,
            })
    latencies = sorted(sample["latencyMs"] for sample in samples)
    return {
        "runId": report["runId"], "receivedWithinTimeout": len(samples),
        "timeouts": timeouts, "invalidClockSamples": invalid_clock,
        "unsuccessfulProbes": sum(probe["status"] != "ok" for probe in report["probes"]),
        "timeoutMs": timeout_ms, "samples": samples,
        "p95Ms": latencies[ceil(0.95 * len(latencies)) - 1] if latencies else None,
        "clockNote": "Writer and browser use separate wall clocks. Negative differences are excluded.",
    }


def publish(session, report, analysis):
    if session.client("sts").get_caller_identity()["Account"] != report["accountId"]:
        raise SystemExit("AWS account does not match the load report")
    dimensions = [{"Name": "RunId", "Value": report["runId"]}]
    metrics = []

    def metric(name, ms, value, unit):
        metrics.append({
            "MetricName": name, "Timestamp": timestamp(ms), "Value": value,
            "Dimensions": dimensions, "Unit": unit,
        })

    for minute, writes in report["successfulByUtcMinuteMs"].items():
        metric("SuccessfulWrites", int(minute), writes, "Count")
    for sample in analysis["samples"]:
        metric("WebsiteLatency", sample["observedAtMs"], sample["latencyMs"], "Milliseconds")
        if sample["freshnessMs"] is not None:
            metric("Top10Freshness", sample["observedAtMs"], sample["freshnessMs"], "Milliseconds")
    if metrics:
        cloudwatch = session.client("cloudwatch")
        for offset in range(0, len(metrics), 100):
            cloudwatch.put_metric_data(Namespace=f"GameLeaderboard/Week{report.get('week', 3)}",
                                       MetricData=metrics[offset:offset + 100])
    return len(metrics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("observations", type=Path)
    parser.add_argument("--timeout-ms", type=int, default=30_000)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if args.timeout_ms < 1:
        parser.error("--timeout-ms must be positive")
    report = json.loads(args.report.read_text(encoding="utf-8"))
    analysis = analyze(report, read_samples(args.observations), args.timeout_ms)
    if args.publish:
        session = boto3.Session(region_name=report["region"])
        analysis["publishedMetricDatums"] = publish(session, report, analysis)
    print(json.dumps(analysis, indent=2))


if __name__ == "__main__":
    main()
