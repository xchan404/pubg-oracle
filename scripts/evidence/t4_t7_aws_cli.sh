#!/usr/bin/env bash
# T4 (S3 versioning + controlled access) and T7 (AWS CLI across EC2, EBS, S3 + a reusable script).
# Run on the operator laptop with the Learner Lab credentials. Read-only except one small test object
# (t4test/testfile.txt, overwritten to create a version) in the existing project bucket. Creates no
# new AWS resources (no snapshot, no volume).
set -u
REGION=us-east-1
INSTANCE_ID=${INSTANCE_ID:-i-0a52583fd325b9e87}
VOLUME_ID=${VOLUME_ID:-vol-07379544f7a798551}
BUCKET=$(aws s3 ls | awk '/pubg-oracle-cse363-/{print $3; exit}')
mask() { sed -E 's/[0-9]{12}/<account-id>/g; s/(X-Amz-(Signature|Credential|Security-Token)=)[^&]*/\1<masked>/g'; }
TD=$(mktemp -d)
# aws.exe on Windows needs a Windows path; on Linux this is the same path
W=$(command -v cygpath >/dev/null 2>&1 && cygpath -w "$TD" || echo "$TD")
echo "### date"; date -u

echo "=============== T4: S3 versioning, presigned URL, public access denied"
echo "### aws s3api get-bucket-versioning / get-public-access-block"
aws s3api get-bucket-versioning --bucket "$BUCKET" --output json | mask
aws s3api get-public-access-block --bucket "$BUCKET" --output json | mask
echo "### upload a new version of t4test/testfile.txt"
echo "version 3 content $(date -u +%FT%TZ)" > "$TD/t4_v3.txt"
aws s3 cp "$W/t4_v3.txt" "s3://$BUCKET/t4test/testfile.txt" --only-show-errors && echo "upload: ok"
echo "### aws s3api list-object-versions --prefix t4test/testfile.txt"
aws s3api list-object-versions --bucket "$BUCKET" --prefix t4test/testfile.txt \
  --query 'Versions[].[VersionId,IsLatest,LastModified,Size]' --output table | mask
OLDEST=$(aws s3api list-object-versions --bucket "$BUCKET" --prefix t4test/testfile.txt \
  --query 'Versions[-1].VersionId' --output text)
echo "### read the OLDEST (prior) version by version id"
aws s3api get-object --bucket "$BUCKET" --key t4test/testfile.txt --version-id "$OLDEST" "$W/t4_old.txt" \
  --query '{VersionId:VersionId,ContentLength:ContentLength}' --output text | mask
echo "content: $(cat "$TD/t4_old.txt")"
echo "### aws s3 presign (300 s) + curl"
URL=$(aws s3 presign "s3://$BUCKET/t4test/testfile.txt" --expires-in 300)
echo "url: $(echo "$URL" | mask)"
curl -s -w "\nHTTP %{http_code}\n" "$URL"
echo "### public URL without signature (expect 403)"
curl -s -o /dev/null -w "HTTP %{http_code}\n" "https://$BUCKET.s3.$REGION.amazonaws.com/t4test/testfile.txt"

echo "=============== T7: AWS CLI operations across EC2, EBS and S3"
echo "### (EC2) bash scripts/aws/ec2_status.sh $INSTANCE_ID"
bash scripts/aws/ec2_status.sh "$INSTANCE_ID" 2>&1 | mask
echo "### (EC2) aws ec2 describe-security-groups (inbound rules)"
aws ec2 describe-security-groups --group-ids sg-0a3c55542b8ad80a4 --region "$REGION" \
  --query 'SecurityGroups[0].IpPermissions[].{Proto:IpProtocol,From:FromPort,To:ToPort,Cidr:IpRanges[].CidrIp|join(`,`,@)}' --output table | mask
echo "### (EBS) aws ec2 describe-volumes"
aws ec2 describe-volumes --volume-ids "$VOLUME_ID" --region "$REGION" \
  --query 'Volumes[].[VolumeId,Size,VolumeType,State,AvailabilityZone,Attachments[0].InstanceId,Attachments[0].Device]' --output table | mask
echo "### (EBS) aws ec2 describe-snapshots (project snapshots)"
aws ec2 describe-snapshots --owner-ids self --region "$REGION" --filters Name=tag:project,Values=cse363 \
  --query 'Snapshots[].[SnapshotId,VolumeSize,State,StartTime]' --output table | mask
echo "### (S3) aws s3 ls backups/postgres/ (dumps written by scripts/backup_pg.sh on EC2)"
aws s3 ls "s3://$BUCKET/backups/postgres/" | mask
echo "### (script error handling) ec2_status.sh with no instance id"
bash scripts/aws/ec2_status.sh "" 2>&1 | mask; echo "exit=${PIPESTATUS[0]}"
rm -rf "$TD"
