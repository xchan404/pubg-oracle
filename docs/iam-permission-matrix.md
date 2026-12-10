# IAM permission matrix (R3)

**Account type:** AWS Academy Learner Lab. IAM users, roles and policies cannot be created there (course brief §11), so the matrix is built on the pre-provisioned roles: `voclabs` for the team (temporary credentials from the lab's *AWS Details*) and `LabRole` for the EC2 workload, attached as the instance profile `LabInstanceProfile`.
**Evidence:** measured on 2026-12-10 11:27 UTC with [`scripts/evidence/iam_checks.sh`](../scripts/evidence/iam_checks.sh) run on the instance (full output below). Account ID and role/profile IDs are masked.

## 1. Who needs what

| Principal | How it authenticates | Actions it needs | Used by (file) | Verified |
|---|---|---|---|---|
| Team (operator laptop) | `voclabs` assumed role, temporary keys from Learner Lab *AWS Details* in `~/.aws/credentials`, never in the repo | `ec2:Describe*`, `ec2:Start/StopInstances`, `ec2:Create/Attach/Detach/DeleteVolume`, `ec2:CreateSnapshot`, `ec2:*SecurityGroup*` (rules), `ec2:Create*Subnet/RouteTable` (setup), `s3:CreateBucket`, `s3:PutBucketVersioning`, `s3:PutPublicAccessBlock`, `s3:ListBucketVersions` | `docs/aws-evidence/step1–step5`, `tests/T5.md`, `tests/T7.md`, `scripts/aws/ec2_status.sh`, `scripts/aws/ebs_snapshot.sh` | yes: the commands in those files ran with these credentials |
| EC2 workload: `api` | instance profile `LabInstanceProfile` → `LabRole` (boto3 default chain, no keys) | `s3:GetObject` (presigned URL for `/media/{key}`) | `api/main.py` (`media_presigned_url`), `services/s3_store.py` | T4 (2026-11-26) |
| EC2 workload: `scheduler` | same | `s3:PutObject` on `exports/*` (CSV sync), `models/*` (retrain artefacts) | `ops/scheduler.py`, `ml/retrain_service.py` | not observed (the export CSVs are absent on the instance, so nothing is uploaded) |
| EC2 host scripts | same | `s3:PutObject`, `s3:GetObject`, `s3:ListBucket` on `backups/*`; `s3api:HeadObject` | `scripts/backup_pg.sh`, `scripts/aws/s3_sync_exports.sh` | yes: `docs/aws-evidence/postgres/08-backup-restore.md` and below |
| `mcp`, `bot`, `db`, `caddy` | — | no AWS access needed | `docker-compose.yml` (no `S3_BUCKET` / AWS variables for these services) | by configuration |

Least privilege, honestly stated: `LabRole` is a broad lab-wide role that we cannot narrow; it allows more than the workload uses (for example `iam:ListUsers` below). The workload *uses* only the S3 actions in the table, on one bucket. If the account allowed custom policies, the role for the instance would be limited to `s3:GetObject`/`s3:PutObject` on `arn:aws:s3:::pubg-oracle-cse363-<account-id>/{backups,exports,models,media}/*` and `s3:ListBucket` on the bucket. That policy is a design, **not deployed**.

## 2. Allowed and denied action test (on the instance, 2026-12-10)

| Test | Command | Expected | Actual |
|---|---|---|---|
| no keys on the host | `env \| grep -c ^AWS_ACCESS_KEY_ID=`; `ls ~/.aws/credentials` | 0; no file | `0`; `No such file or directory` |
| role in use | `aws sts get-caller-identity` | `assumed-role/LabRole/<instance-id>` | `arn:aws:sts::<account-id>:assumed-role/LabRole/i-0a52583fd325b9e87` |
| **allowed** | `aws s3 cp` put / get / `aws s3 rm` on `s3://<bucket>/evidence/iam-evidence.txt` | succeeds | `put: ok`, content read back, `delete: ok` |
| allowed (read) | `aws ec2 describe-instances` | succeeds | instance row with the instance profile ARN |
| **denied** | `aws iam create-user --user-name t6-test-user` | `AccessDenied` | `AccessDenied ... is not authorized to perform: iam:CreateUser ... because no identity-based policy allows the iam:CreateUser action`, exit code 254 |
| allowed although unused | `aws iam list-users --max-items 1` | (shows LabRole's breadth) | `{"Users": []}`, exit 0 |

## 3. Why an instance role instead of access keys

- **Nothing to leak:** the instance gets short-lived credentials from the instance metadata service, rotated automatically; no key exists in `.env`, in the image or in git (the check above found none on the host). An embedded access key is long-lived and works from anywhere once copied.
- **Scoped to the machine:** the credentials are bound to this instance (the session name is the instance ID), so CloudTrail shows which machine acted.
- **No rotation chores:** removing the role from the instance revokes access at once; keys would have to be found and deleted everywhere they were copied.
- **Learner Lab rule:** permanent access keys are not allowed (brief §11: "Do not use them. On EC2 use the instance profile").

Source: AWS, *IAM roles for Amazon EC2*, https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/iam-roles-for-amazon-ec2.html (listed in the brief's references).

## 4. Raw output

```text
### date
Thu Dec 10 11:27:08 UTC 2026
### credentials source (no keys in env or files)
0
ls: cannot access '/home/ec2-user/.aws/credentials': No such file or directory
### instance profile attached (IMDSv2)
{
  "Code" : "Success",
  "LastUpdated" : "2026-12-10T11:06:07Z",
  "InstanceProfileArn" : "arn:aws:iam::<account-id>:instance-profile/LabInstanceProfile",
  "InstanceProfileId" : "AIPA<masked>"
}
### aws sts get-caller-identity
{
    "UserId": "AROA<masked>:i-0a52583fd325b9e87",
    "Account": "<account-id>",
    "Arn": "arn:aws:sts::<account-id>:assumed-role/LabRole/i-0a52583fd325b9e87"
}
### ALLOWED: s3 list / put / get / delete in the project bucket
                           PRE backups/
                           PRE exports/
                           PRE t4test/
                           PRE test/
put: ok
iam-evidence 2026-12-10T11:27:09Z
delete: ok
### ALLOWED: ec2 describe (read-only)
i-0a52583fd325b9e87	t3.micro	running	arn:aws:iam::<account-id>:instance-profile/LabInstanceProfile
### DENIED: aws iam create-user

aws: [ERROR]: An error occurred (AccessDenied) when calling the CreateUser operation: User: arn:aws:sts::<account-id>:assumed-role/LabRole/i-0a52583fd325b9e87 is not authorized to perform: iam:CreateUser on resource: arn:aws:iam::<account-id>:user/t6-test-user because no identity-based policy allows the iam:CreateUser action. Go to https://us-east-1.console.aws.amazon.com/iam/home?region=us-east-1#/authorization-details/<masked> for complete details, or call the GetRequestAuthorizationDetails API with the following authorization id: <masked>
aws exit=254
### iam read: aws iam list-users (LabRole allows this read call)
{
    "Users": []
}
aws exit=0
```
