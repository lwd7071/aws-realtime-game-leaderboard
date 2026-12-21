"""Restore Scores into an isolated stream, Lambda and IAM-authenticated API."""

import argparse
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic, sleep, time_ns
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.exceptions import ClientError


def utc_now():
    return datetime.now(timezone.utc)


def zip_lambda(source):
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("lambda_function.py", source.read_bytes())
    return buffer.getvalue()


def all_scores(table):
    options = {"ConsistentRead": True}
    while True:
        page = table.scan(**options)
        yield from page["Items"]
        cursor = page.get("LastEvaluatedKey")
        if not cursor:
            return
        options["ExclusiveStartKey"] = cursor


def get_api(session, url):
    signed = AWSRequest(method="GET", url=url)
    credentials = session.get_credentials().get_frozen_credentials()
    SigV4Auth(credentials, "execute-api", session.region_name).add_auth(signed)
    request = Request(url, headers=dict(signed.headers))
    try:
        with urlopen(request, timeout=10) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("account_id")
    parser.add_argument("--region", choices=("us-east-1", "us-west-2"), default="us-east-1")
    parser.add_argument("--known-player", required=True)
    parser.add_argument("--known-update", required=True)
    parser.add_argument("--writer", type=Path, required=True)
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new output path. Review any resources listed by a previous attempt.")
    writer, reader = zip_lambda(args.writer), zip_lambda(args.reader)
    session = boto3.Session(region_name=args.region)
    account = session.client("sts").get_caller_identity()["Account"]
    if account != args.account_id:
        parser.error("The current credentials do not match the expected account.")

    dy = session.client("dynamodb")
    db = session.resource("dynamodb")
    lambda_client = session.client("lambda")
    api = session.client("apigatewayv2")
    source = db.Table("Scores")
    source_board = db.Table("Leaderboard")
    source_table = dy.describe_table(TableName=source.name)["Table"]
    pitr = dy.describe_continuous_backups(TableName=source.name)["ContinuousBackupsDescription"]["PointInTimeRecoveryDescription"]
    if pitr["PointInTimeRecoveryStatus"] != "ENABLED":
        parser.error("Scores must have PITR enabled.")
    known = source.get_item(Key={"playerId": args.known_player}, ConsistentRead=True)["Item"]
    if known["updateId"] != args.known_update or int(known["updatedAt"]) / 1000 >= pitr["LatestRestorableDateTime"].timestamp():
        parser.error("The expected player version must predate the latest restore point.")
    source_mapping = lambda_client.list_event_source_mappings(
        FunctionName="update-leaderboard", EventSourceArn=source_table["LatestStreamArn"],
    )["EventSourceMappings"][0]
    initial_board = source_board.get_item(Key={"leaderboardId": "GLOBAL"}, ConsistentRead=True)["Item"]
    workload_tags = {"Project": "aws-realtime-game-leaderboard", "Owner": "24110202", "Purpose": "PITR-drill"}
    suffix = utc_now().strftime("%m%d-%H%M%S")
    recovered_name = f"Scores-pitr-{suffix}"
    board_name = f"Leaderboard-pitr-{suffix}"
    writer_name = f"update-leaderboard-pitr-{suffix}"
    reader_name = f"get-leaderboard-pitr-{suffix}"
    role = f"arn:aws:iam::{account}:role/LabRole"
    tags = [{"Key": key, "Value": value} for key, value in workload_tags.items()]
    evidence = {
        "accountId": account, "region": args.region, "role": role, "sourceTable": source.name,
        "restorePointUtc": pitr["LatestRestorableDateTime"].isoformat(),
        "sourceMappingBefore": {key: source_mapping.get(key) for key in ("UUID", "State", "BatchSize", "ParallelizationFactor")},
        "resources": {"scores": recovered_name, "leaderboard": board_name, "writer": writer_name, "reader": reader_name},
        "timeline": {},
    }

    def save():
        temporary = args.output.with_suffix(".tmp")
        temporary.write_text(json.dumps(evidence, indent=2, default=str) + "\n", encoding="utf-8")
        temporary.replace(args.output)

    started = monotonic()

    def mark(label):
        evidence["timeline"][label] = {"atUtc": utc_now().isoformat(), "secondsSinceStart": round(monotonic() - started, 3)}
        save()
        print(label, evidence["timeline"][label], flush=True)

    try:
        mark("restoreRequested")
        restored = dy.restore_table_to_point_in_time(
            SourceTableName=source.name, TargetTableName=recovered_name,
            RestoreDateTime=pitr["LatestRestorableDateTime"],
        )["TableDescription"]
        evidence["restoredTableArn"] = restored["TableArn"]
        evidence["initialRestoreStatus"] = restored["TableStatus"]
        mark("restoreAccepted")
        dy.get_waiter("table_exists").wait(TableName=recovered_name, WaiterConfig={"Delay": 5, "MaxAttempts": 144})
        mark("scoresActive")
        recovery = db.Table(recovered_name)
        restored_item = recovery.get_item(Key={"playerId": args.known_player}, ConsistentRead=True)["Item"]
        for field in ("playerId", "score", "updateId", "updatedAt"):
            if restored_item[field] != known[field]:
                raise RuntimeError(f"Restored marker did not match the source: {field}.")
        evidence["restoredMarker"] = {**restored_item, "score": int(restored_item["score"]), "updatedAt": int(restored_item["updatedAt"])}
        dy.tag_resource(ResourceArn=restored["TableArn"], Tags=tags)
        dy.update_table(TableName=recovered_name, StreamSpecification={"StreamEnabled": True, "StreamViewType": "NEW_AND_OLD_IMAGES"})
        dy.create_table(
            TableName=board_name, BillingMode="PAY_PER_REQUEST", Tags=tags,
            AttributeDefinitions=[{"AttributeName": "leaderboardId", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "leaderboardId", "KeyType": "HASH"}],
        )
        function_arns = {}
        for name, package, variables in (
            (writer_name, writer, {"SCORES_TABLE": recovered_name, "LEADERBOARD_TABLE": board_name}),
            (reader_name, reader, {"LEADERBOARD_TABLE": board_name}),
        ):
            function_arns[name] = lambda_client.create_function(
                FunctionName=name, Runtime="python3.12", Role=role,
                Handler="lambda_function.lambda_handler", Code={"ZipFile": package},
                Timeout=20, MemorySize=128, Environment={"Variables": variables}, Tags=workload_tags,
            )["FunctionArn"]
            lambda_client.get_waiter("function_active_v2").wait(FunctionName=name, WaiterConfig={"Delay": 3, "MaxAttempts": 40})
            lambda_client.put_function_concurrency(FunctionName=name, ReservedConcurrentExecutions=1)
        dy.get_waiter("table_exists").wait(TableName=board_name, WaiterConfig={"Delay": 3, "MaxAttempts": 50})
        dy.get_waiter("table_exists").wait(TableName=recovered_name, WaiterConfig={"Delay": 3, "MaxAttempts": 50})
        stream = dy.describe_table(TableName=recovered_name)["Table"]["LatestStreamArn"]
        mapping = lambda_client.create_event_source_mapping(
            EventSourceArn=stream, FunctionName=writer_name, StartingPosition="TRIM_HORIZON",
            BatchSize=10, ParallelizationFactor=1, MaximumBatchingWindowInSeconds=1, Enabled=True, Tags=workload_tags,
        )
        evidence["resources"]["mappingUuid"] = mapping["UUID"]
        route_api = api.create_api(Name=f"leaderboard-pitr-{suffix}", ProtocolType="HTTP", Tags=workload_tags)
        api_id = route_api["ApiId"]
        evidence["resources"]["apiId"] = api_id
        save()
        integration = api.create_integration(
            ApiId=api_id, IntegrationType="AWS_PROXY", IntegrationUri=function_arns[reader_name], PayloadFormatVersion="2.0",
        )
        api.create_route(
            ApiId=api_id, RouteKey="GET /leaderboard", AuthorizationType="AWS_IAM",
            Target=f"integrations/{integration['IntegrationId']}",
        )
        lambda_client.add_permission(
            FunctionName=reader_name, StatementId="allow-drill-api-get-leaderboard",
            Action="lambda:InvokeFunction", Principal="apigateway.amazonaws.com",
            SourceArn=f"arn:aws:execute-api:{args.region}:{account}:{api_id}/drill/GET/leaderboard",
        )
        api.create_stage(ApiId=api_id, StageName="drill", AutoDeploy=True, Tags=workload_tags)
        endpoint = f"{route_api['ApiEndpoint']}/drill/leaderboard"
        evidence["api"] = {"method": "GET", "route": "/leaderboard", "authorization": "AWS_IAM"}
        mark("recoveryPathConfigured")

        entries = list(all_scores(recovery))
        probe = f"pitr-{suffix}"
        score = max(int(row["score"]) for row in entries) + 1
        item = {"playerId": probe, "playerName": "PITR test", "score": score, "updateId": probe, "updatedAt": time_ns() // 1_000_000}
        recovery.put_item(Item=item, ConditionExpression="attribute_not_exists(playerId)")
        entries.append(item)
        expected = sorted(entries, key=lambda row: (-int(row["score"]), row["playerId"]))[:10]
        expected_ranking = [(row["playerId"], int(row["score"]), row.get("updateId")) for row in expected]
        evidence["probe"] = item
        evidence["expectedRanks"] = expected_ranking
        mark("probeWritten")
        deadline = monotonic() + 420
        while monotonic() < deadline:
            http_status, body = get_api(session, endpoint)
            candidates = body.get("topPlayers", []) if http_status == 200 else []
            observed = [(row["playerId"], row["score"], row["updateId"]) for row in candidates]
            if observed == expected_ranking and [p["rank"] for p in candidates] == list(range(1, len(expected) + 1)):
                evidence["api"]["status"] = http_status
                evidence["api"]["body"] = body
                mark("apiValidated")
                break
            sleep(4)
        else:
            raise TimeoutError(f"API did not return the restored ranking before the deadline, last HTTP {http_status}.")

        source_marker = source.get_item(Key={"playerId": args.known_player}, ConsistentRead=True)["Item"]
        source_probe = source.get_item(Key={"playerId": probe}, ConsistentRead=True).get("Item")
        source_global = source_board.get_item(Key={"leaderboardId": "GLOBAL"}, ConsistentRead=True)["Item"]
        evidence["sourceChecks"] = {
            "markerUnchanged": source_marker == known, "drillProbeAbsent": source_probe is None,
            "sourceGlobalUnchanged": source_global == initial_board,
        }
        evidence["restoreSeconds"] = evidence["timeline"]["scoresActive"]["secondsSinceStart"]
        evidence["rtoSeconds"] = evidence["timeline"]["apiValidated"]["secondsSinceStart"]
        evidence["status"] = "Verified"
        save()
    except Exception as error:
        evidence["status"] = "Incomplete"
        evidence["failure"] = {"type": type(error).__name__}
        if isinstance(error, ClientError):
            evidence["failure"].update(operation=error.operation_name, code=error.response["Error"]["Code"])
        mark("stopped")
        raise


if __name__ == "__main__":
    main()
