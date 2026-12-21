#!/usr/bin/env bash
set -euo pipefail
export AWS_PAGER=""

if (( $# != 3 )); then
  echo "Usage: bash $0 ACCOUNT_ID REGION FUNCTION_NAME" >&2
  exit 2
fi

account_id=$1
region=$2
function_name=$3
case "$region" in
  us-east-1|us-west-2) ;;
  *) echo "Learner Lab region must be us-east-1 or us-west-2" >&2; exit 2 ;;
esac

actual_account=$(aws sts get-caller-identity --region "$region" --query Account --output text)
if [[ "$actual_account" != "$account_id" ]]; then
  echo "Expected account $account_id, got $actual_account" >&2
  exit 1
fi

aws lambda get-function-configuration --region "$region" --function-name "$function_name" \
  --query '{Name:FunctionName,State:State,Role:Role}' --output json >&2

topic_name="game-leaderboard-${function_name}-alarms"
tags=(Key=Project,Value=aws-realtime-game-leaderboard Key=Owner,Value=24110202)
topic_arn=$(aws sns create-topic --region "$region" --name "$topic_name" \
  --tags "${tags[@]}" --query TopicArn --output text)
aws sns tag-resource --region "$region" --resource-arn "$topic_arn" --tags "${tags[@]}"

put_alarm() {
  local metric=$1 statistic=$2 threshold=$3 comparison=$4 periods=$5 datapoints=$6 missing=$7
  local alarm_name="${topic_name}-${metric}"
  aws cloudwatch put-metric-alarm --region "$region" \
    --alarm-name "$alarm_name" \
    --alarm-description "${function_name}: ${metric} (${statistic})" \
    --namespace AWS/Lambda --metric-name "$metric" --statistic "$statistic" \
    --dimensions "Name=FunctionName,Value=${function_name}" \
    --period 60 --threshold "$threshold" --comparison-operator "$comparison" \
    --evaluation-periods "$periods" --datapoints-to-alarm "$datapoints" \
    --treat-missing-data "$missing" --actions-enabled --alarm-actions "$topic_arn" \
    --tags "${tags[@]}"
  aws cloudwatch tag-resource --region "$region" \
    --resource-arn "arn:aws:cloudwatch:$region:$account_id:alarm:$alarm_name" --tags "${tags[@]}"
}

put_alarm Errors Sum 1 GreaterThanOrEqualToThreshold 1 1 notBreaching
put_alarm Throttles Sum 1 GreaterThanOrEqualToThreshold 1 1 notBreaching
put_alarm IteratorAge Maximum 5000 GreaterThanThreshold 3 2 missing

aws cloudwatch describe-alarms --region "$region" \
  --alarm-names "${topic_name}-Errors" "${topic_name}-Throttles" "${topic_name}-IteratorAge" \
  --output json
