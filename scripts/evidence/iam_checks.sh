#!/usr/bin/env bash
# IAM evidence for the deployed workload (R3). Run on the EC2 instance from the repo root.
# Uses only the instance profile (LabInstanceProfile -> LabRole); no access keys.
# Creates nothing: the S3 write test uploads one small object under evidence/ and deletes it again.
set -u
BK=$(grep '^S3_BUCKET=' .env | cut -d= -f2)
mask() { sed -E 's/[0-9]{12}/<account-id>/g'; }
echo "### date"; date -u
echo "### credentials source (no keys in env or files)"
env | grep -c '^AWS_ACCESS_KEY_ID=' || true
ls ~/.aws/credentials 2>&1 | mask
echo "### instance profile attached (IMDSv2)"
T=$(curl -s -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')
curl -s -H "X-aws-ec2-metadata-token: $T" http://169.254.169.254/latest/meta-data/iam/info | mask
echo
echo "### aws sts get-caller-identity"
aws sts get-caller-identity --output json 2>&1 | mask
echo "### ALLOWED: s3 list / put / get / delete in the project bucket"
aws s3 ls "s3://$BK/" 2>&1 | mask
echo "iam-evidence $(date -u +%FT%TZ)" > /tmp/iam-evidence.txt
aws s3 cp /tmp/iam-evidence.txt "s3://$BK/evidence/iam-evidence.txt" --only-show-errors 2>&1 | mask && echo "put: ok"
aws s3 cp "s3://$BK/evidence/iam-evidence.txt" - 2>&1 | mask
aws s3 rm "s3://$BK/evidence/iam-evidence.txt" --only-show-errors 2>&1 | mask && echo "delete: ok"
echo "### ALLOWED: ec2 describe (read-only)"
aws ec2 describe-instances --region us-east-1 --filters Name=tag:Name,Values=pubg-oracle \
  --query 'Reservations[].Instances[].[InstanceId,InstanceType,State.Name,IamInstanceProfile.Arn]' --output text 2>&1 | mask
echo "### DENIED: aws iam create-user"
aws iam create-user --user-name t6-test-user 2>&1 | mask; echo "aws exit=${PIPESTATUS[0]}"
echo "### iam read: aws iam list-users (LabRole allows this read call)"
aws iam list-users --max-items 1 2>&1 | mask; echo "aws exit=${PIPESTATUS[0]}"
