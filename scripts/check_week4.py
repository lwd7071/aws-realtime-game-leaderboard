"""Check two independent load windows against browser and CloudWatch data."""
import argparse
import csv
from datetime import datetime, timedelta
import json
from pathlib import Path

from measure_load import analyze, read_samples


def check_run(folder, number):
    def path(suffix):
        return folder / f"run{number}-{suffix}"

    load = json.loads(path("load.json").read_text(encoding="utf8"))
    dashboard = json.loads(path("dashboard.json").read_text(encoding="utf8"))
    start, end = (datetime.fromisoformat(dashboard[k]) for k in ("start", "end"))
    started = datetime.fromisoformat(load["startedAtUtc"])
    finished = datetime.fromisoformat(load["endedAtUtc"])
    if not start <= started <= finished < end or end < finished + timedelta(seconds=30):
        raise ValueError("Dashboard must cover writes and the 30-second observation tail")
    ids = {metric[3] for widget in dashboard["widgets"]
           for metric in widget["properties"]["metrics"] if metric[2] == "RunId"}
    if ids != {load["runId"]}:
        raise ValueError("Dashboard RunId does not match the load")
    result = analyze(load, read_samples(path("browser.csv")), 30000)
    metrics = {}
    with path("cloudwatch.csv").open(newline="", encoding="utf8") as stream:
        for row in csv.DictReader(stream):
            if row["queryStatus"] != "Complete":
                raise ValueError("Incomplete CloudWatch query")
            if not row["timestampUtc"]:
                continue
            minute = datetime.fromisoformat(row["timestampUtc"])
            points = metrics.setdefault(row["metric"], {})
            if not start <= minute < end or minute in points:
                raise ValueError("Unexpected or duplicate CloudWatch minute")
            points[minute] = float(row["value"])

    def values(key):
        if not metrics.get(key):
            raise ValueError(f"Missing {key} for run {number}")
        return metrics[key].values()

    writes = load["successfulWithinWindow"]
    fresh = [s["freshnessMs"] for s in result["samples"] if s["freshnessMs"] is not None]
    if (sum(values("writes")) != load["successful"]
            or sum(values("samples")) != result["receivedWithinTimeout"]
            or not fresh or max(values("freshness")) != max(fresh)):
        raise ValueError("CloudWatch totals or freshness differ from local observations")
    values("latency")
    return dict(runId=load["runId"], accountId=load["accountId"], region=load["region"],
                start=start.isoformat(), endExclusive=end.isoformat(),
                successfulWithin60s=writes, targetMet=writes >= 1000,
                averageWritesPerSecond=round(writes / 60, 3),
                received=result["receivedWithinTimeout"], timeouts=result["timeouts"],
                invalidClock=result["invalidClockSamples"], failedProbes=result["unsuccessfulProbes"],
                p95Ms=result["p95Ms"], maxFreshnessMs=max(fresh),
                maxIteratorAgeMs=max(values("iterator")),
                writerThrottles=sum(values("writer_throttles")),
                readerThrottles=sum(values("reader_throttles"))), load


def check_pair(folder):
    (a, first), (b, second) = [check_run(folder, i) for i in (1, 2)]
    if datetime.fromisoformat(a["endExclusive"]) > datetime.fromisoformat(b["start"]):
        raise ValueError("Overlapping CloudWatch windows")
    if a["runId"] == b["runId"]:
        raise ValueError("Repeated run ID")
    for field in ("accountId", "region", "method", "table", "scheduled", "updatesPerTransaction",
                  "configuredPlayers", "configuredSamples", "windowSeconds", "sendScheduleSeconds"):
        if first[field] != second[field]:
            raise ValueError(f"Different {field}")
    if any(load.get("week") != 4 or load["windowSeconds"] != 60 for load in (first, second)):
        raise ValueError("Expected two Week 4 runs with 60-second deadlines")
    cleanup = json.loads((folder / "cleanup.json").read_text(encoding="utf8"))
    if datetime.fromisoformat(cleanup["startedAtUtc"]) < datetime.fromisoformat(b["endExclusive"]):
        raise ValueError("Cleanup started before the end of the second window")
    if set(cleanup["runIds"]) != {a["runId"], b["runId"]} or cleanup["remaining"] != 0:
        raise ValueError("Check cleanup for both runs")
    return [a, b]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    runs = check_pair(parser.parse_args().folder)
    print(json.dumps(runs, indent=2))
    if not all(run["targetMet"] for run in runs):
        raise SystemExit(1)
