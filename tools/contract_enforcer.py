#!/usr/bin/env python3
"""CLI tool to diff a mock SQL schema migration against a YAML schema contract."""

import argparse
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(2)


TYPE_ALIASES = {
    "TEXT": "VARCHAR",
    "STRING": "VARCHAR",
    "INT": "INTEGER",
    "BIGINT": "INTEGER",
    "FLOAT": "DOUBLE",
    "NUMERIC": "DOUBLE",
    "DECIMAL": "DOUBLE",
    "DATETIME": "TIMESTAMP",
    "TIMESTAMPTZ": "TIMESTAMP",
}


def normalize_type(raw_type: str) -> str:
    base = re.sub(r"\(.*\)", "", raw_type or "").strip().upper()
    return TYPE_ALIASES.get(base, base)


def load_contract(contract_path: Path) -> dict:
    data = yaml.safe_load(contract_path.read_text(encoding="utf-8")) or {}
    columns = {}
    for col_name, spec in (data.get("columns") or {}).items():
        columns[col_name.lower()] = {
            "name": col_name,
            "type": normalize_type(spec.get("type", "")),
            "nullable": bool(spec.get("nullable", True)),
        }
    return {
        "table": (data.get("table") or "").lower(),
        "columns": columns,
    }


def parse_sql_migration(sql_text: str) -> dict:
    # Strip SQL comments
    cleaned = re.sub(r"--.*?$", "", sql_text, flags=re.MULTILINE)
    statements = [s.strip() for s in cleaned.split(";") if s.strip()]

    dropped_columns = set()
    added_columns = {}
    altered_types = {}
    nullability_changes = {}

    for stmt in statements:
        upper = " ".join(stmt.upper().split())

        # ALTER TABLE ... DROP COLUMN [IF EXISTS] col
        m = re.search(
            r"ALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?[\w.\"]+\s+DROP\s+COLUMN\s+(?:IF\s+EXISTS\s+)?\"?(\w+)\"?",
            stmt,
            flags=re.IGNORECASE,
        )
        if m:
            col = m.group(1).lower()
            dropped_columns.add(col)
            added_columns.pop(col, None)
            continue

        # ALTER TABLE ... ALTER COLUMN col TYPE new_type
        m = re.search(
            r"ALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?[\w.\"]+\s+ALTER\s+COLUMN\s+\"?(\w+)\"?\s+(?:SET\s+DATA\s+)?TYPE\s+([A-Z0-9_()]+)",
            stmt,
            flags=re.IGNORECASE,
        )
        if m:
            col = m.group(1).lower()
            altered_types[col] = normalize_type(m.group(2))
            continue

        # ALTER TABLE ... ALTER COLUMN col [SET|DROP] NOT NULL
        m = re.search(
            r"ALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?[\w.\"]+\s+ALTER\s+COLUMN\s+\"?(\w+)\"?\s+(SET|DROP)\s+NOT\s+NULL",
            stmt,
            flags=re.IGNORECASE,
        )
        if m:
            col = m.group(1).lower()
            nullability_changes[col] = False if m.group(2).upper() == "SET" else True
            continue

        # ALTER TABLE ... ADD COLUMN [IF NOT EXISTS] col TYPE [NOT NULL]
        m = re.search(
            r"ALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?[\w.\"]+\s+ADD\s+(?:COLUMN\s+)?(?:IF\s+NOT\s+EXISTS\s+)?\"?(\w+)\"?\s+([A-Z0-9_()]+)(.*)",
            stmt,
            flags=re.IGNORECASE,
        )
        if m:
            col = m.group(1).lower()
            col_type = normalize_type(m.group(2))
            nullable = "NOT NULL" not in upper
            added_columns[col] = {"name": m.group(1), "type": col_type, "nullable": nullable}
            dropped_columns.discard(col)
            continue

        # CREATE TABLE ... (col TYPE ..., ...)
        m = re.search(
            r"CREATE\s+(?:OR\s+REPLACE\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[\w.\"]+\s*\((.*)\)",
            stmt,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if m:
            body = m.group(1)
            for part in body.split(","):
                part = part.strip()
                if not part or re.match(r"^(PRIMARY|FOREIGN|UNIQUE|CHECK|CONSTRAINT)\b", part, re.I):
                    continue
                tokens = part.split()
                if len(tokens) >= 2:
                    col = tokens[0].strip('"').lower()
                    col_type = normalize_type(tokens[1])
                    nullable = "NOT NULL" not in part.upper()
                    added_columns[col] = {"name": tokens[0].strip('"'), "type": col_type, "nullable": nullable}

    return {
        "dropped_columns": dropped_columns,
        "added_columns": added_columns,
        "altered_types": altered_types,
        "nullability_changes": nullability_changes,
    }


def diff_contract_vs_migration(contract: dict, migration: dict) -> list[str]:
    violations = []
    expected_cols = contract["columns"]

    for col_key in sorted(migration["dropped_columns"]):
        if col_key in expected_cols:
            spec = expected_cols[col_key]
            req = " (REQUIRED / NOT NULL)" if not spec["nullable"] else ""
            violations.append(f"COLUMN_DROPPED: '{spec['name']}' was dropped from contract{req}.")

    for col_key, new_type in sorted(migration["altered_types"].items()):
        if col_key in expected_cols:
            spec = expected_cols[col_key]
            if new_type != spec["type"]:
                violations.append(
                    f"TYPE_MISMATCH: '{spec['name']}' changed from {spec['type']} to {new_type}."
                )

    for col_key, new_nullable in sorted(migration["nullability_changes"].items()):
        if col_key in expected_cols:
            spec = expected_cols[col_key]
            if not spec["nullable"] and new_nullable:
                violations.append(
                    f"NULLABILITY_RELAXED: '{spec['name']}' cannot become nullable (contract requires NOT NULL)."
                )

    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Enforce YAML schema contract against SQL migration.")
    parser.add_argument("--sql", required=True, type=Path, help="Path to mock SQL migration file")
    parser.add_argument("--contract", required=True, type=Path, help="Path to YAML contract file")
    args = parser.parse_args()

    if not args.sql.exists():
        print(f"ERROR: SQL file not found: {args.sql}", file=sys.stderr)
        return 2
    if not args.contract.exists():
        print(f"ERROR: Contract file not found: {args.contract}", file=sys.stderr)
        return 2

    contract = load_contract(args.contract)
    sql_text = args.sql.read_text(encoding="utf-8")
    migration = parse_sql_migration(sql_text)
    violations = diff_contract_vs_migration(contract, migration)

    if violations:
        print(f"CONTRACT VIOLATION ({args.sql}):")
        for v in violations:
            print(f"  - {v}")
        return 1

    print(f"CONTRACT OK ({args.sql}): No breaking changes detected against {args.contract}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
