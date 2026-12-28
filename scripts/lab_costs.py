"""Export month-to-date API Gateway and S3 charges for one Lab account."""
import argparse
from datetime import datetime, timedelta, timezone
import json

import boto3

SERVICES = ("Amazon API Gateway", "Amazon Simple Storage Service")
METRIC = "NetUnblendedCost"


def collect(client, today):
    period = {"Start": today.replace(day=1).isoformat(),
              "End": (today + timedelta(days=1)).isoformat()}
    query = dict(TimePeriod=period, Granularity="MONTHLY", Metrics=[METRIC],
                 Filter={"Dimensions": {"Key": "SERVICE", "Values": list(SERVICES)}},
                 GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}])
    costs = dict.fromkeys(SERVICES)
    estimated = False
    while True:
        page = client.get_cost_and_usage(**query)
        for row in page["ResultsByTime"]:
            estimated |= row["Estimated"]
            for group in row["Groups"]:
                costs[group["Keys"][0]] = group["Metrics"][METRIC]
        if not page.get("NextPageToken"):
            break
        query["NextPageToken"] = page["NextPageToken"]
    return dict(periodEndExclusive=period["End"], periodStart=period["Start"],
                metric=METRIC, estimated=estimated, costs=costs,
                scope="Lab account, all regions. Null means no service row returned.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--account", required=True)
    args = parser.parse_args()
    session = boto3.Session(region_name="us-east-1")
    account = session.client("sts").get_caller_identity()["Account"]
    if account != args.account:
        raise SystemExit("Unexpected Lab account")
    now = datetime.now(timezone.utc)
    result = collect(session.client("ce"), now.date())
    print(json.dumps(dict(accountId=account, checkedAtUtc=now.isoformat(),
                          endpointRegion=session.region_name, **result), indent=2))
