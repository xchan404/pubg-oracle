"""
Generate a per-user Bearer token for the PUBG Oracle MCP server.

Generates a cryptographically random token (secrets.token_urlsafe(32)),
prints the raw token ONCE to stdout, and stores only its SHA-256 hash.

Usage:
  python scripts/create_mcp_token.py --user alice --role write
  python scripts/create_mcp_token.py --user reader --role read --store data/mcp_tokens.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import secrets
import sys
from datetime import UTC, datetime
from pathlib import Path

USER_ID_RE = re.compile(r"^[a-zA-Z0-9._-]{1,64}$")
DEFAULT_STORE = Path(__file__).resolve().parent.parent / "data" / "mcp_tokens.json"


def create_token_record(
    *,
    user_id: str,
    role: str,
    label: str = "",
    store_path: Path | None = None,
    write_file: bool = True,
) -> tuple[str, dict[str, str], list[dict[str, str]]]:
    if not USER_ID_RE.match(user_id):
        raise ValueError("user_id must match ^[a-zA-Z0-9._-]{1,64}$")
    if role not in ("read", "write"):
        raise ValueError("role must be 'read' or 'write'")

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    record = {
        "token_hash": token_hash,
        "user_id": user_id,
        "role": role,
        "label": label,
        "created_at": datetime.now(UTC).isoformat(),
    }

    records: list[dict[str, str]] = []
    if write_file and store_path is not None:
        if store_path.exists():
            try:
                loaded = json.loads(store_path.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    records = loaded
            except json.JSONDecodeError:
                records = []
        records.append(record)
        store_path.parent.mkdir(parents=True, exist_ok=True)
        store_path.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    else:
        records = [record]

    return raw_token, record, records


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a hashed per-user MCP Bearer token.")
    parser.add_argument("--user", required=True, help="User ID (1-64 chars: a-zA-Z0-9._-)")
    parser.add_argument("--role", required=True, choices=["read", "write"], help="Token role")
    parser.add_argument("--label", default="", help="Optional human label (e.g. 'claude', 'codex')")
    parser.add_argument(
        "--store",
        default=str(DEFAULT_STORE),
        help="Path to JSON token hash store (default: data/mcp_tokens.json)",
    )
    parser.add_argument(
        "--env-only",
        action="store_true",
        help="Do not write a file; only print the token and MCP_TOKENS_JSON entry",
    )
    args = parser.parse_args()

    store_path = Path(args.store)
    raw_token, record, all_records = create_token_record(
        user_id=args.user,
        role=args.role,
        label=args.label,
        store_path=store_path,
        write_file=not args.env_only,
    )

    print("=== PUBG Oracle MCP Token (SHOWN ONCE - SAVE NOW) ===")
    print(f"User ID : {record['user_id']}")
    print(f"Role    : {record['role']}")
    print(f"Token   : {raw_token}")
    print(f"SHA-256 : {record['token_hash']}")
    if not args.env_only:
        print(f"Stored  : {store_path}")
    print("\nFor .env (MCP_TOKENS_JSON):")
    print(f"MCP_TOKENS_JSON='{json.dumps(all_records, separators=(',', ':'))}'")
    return 0


if __name__ == "__main__":
    sys.exit(main())
