"""Fetch public datasets defined in ml/datasets.json into ml/data/raw/<key>.csv."""

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd
from ucimlrepo import fetch_ucirepo

ML_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = ML_DIR / "datasets.json"
RAW_DIR = ML_DIR / "data" / "raw"


def load_entry(entry: dict[str, Any]) -> pd.DataFrame:
    """Download one dataset entry as a pandas DataFrame."""
    loader = entry["loader"]
    if loader == "csv_url":
        df = pd.read_csv(
            entry["url"],
            header=entry.get("header"),
            names=entry.get("columns"),
        )
    elif loader == "ucimlrepo":
        ds = fetch_ucirepo(id=entry["uci_id"])
        df = pd.concat([ds.data.features, ds.data.targets], axis=1)
    else:
        raise ValueError(f"Unsupported loader '{loader}' for dataset '{entry['key']}'")
    return df


def validate_manifest_columns(entry: dict[str, Any], df: pd.DataFrame) -> None:
    """Assert that every column referenced in datasets.json exists in df."""
    cols = set(df.columns.astype(str))
    referenced: list[str] = [entry["target"]]
    for field in ("columns", "zero_is_missing", "drop", "use_features"):
        if entry.get(field):
            referenced.extend(entry[field])

    missing = [c for c in referenced if c not in cols]
    if missing:
        raise AssertionError(
            f"Dataset '{entry['key']}' missing manifest column(s): {missing}. "
            f"Actual columns: {list(df.columns)}"
        )


def compute_positive_rate(entry: dict[str, Any], df: pd.DataFrame) -> str:
    """Compute a readable positive class balance summary."""
    target_col = entry["target"]
    series = df[target_col]
    pos = entry["positive"]
    if pos == "greater_than_0":
        pos_count = int((pd.to_numeric(series, errors="coerce") > 0).sum())
    elif isinstance(pos, str):
        pos_count = int(series.astype(str).str.strip().str.lower().eq(pos.lower()).sum())
    else:
        pos_count = int(pd.to_numeric(series, errors="coerce").eq(pos).sum())
    total = len(series)
    pct = (pos_count / total * 100.0) if total else 0.0
    return f"{pos_count}/{total} ({pct:.1f}%)"


def main() -> int:
    parser = argparse.ArgumentParser(description="Download Sparkers Health training datasets.")
    parser.add_argument(
        "--include-optional",
        action="store_true",
        help="Also download datasets marked optional in datasets.json.",
    )
    parser.add_argument(
        "--key",
        type=str,
        default=None,
        help="Download only a single dataset key.",
    )
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    summary_rows: list[dict[str, Any]] = []

    for entry in manifest["datasets"]:
        key = entry["key"]
        if args.key and key != args.key:
            continue
        if entry.get("optional") and not args.include_optional and args.key != key:
            print(f"[SKIP] {key} (optional; pass --include-optional to fetch)")
            continue

        print(f"\n[FETCH] {key} ({entry['loader']})...")
        df = load_entry(entry)
        print(f"  shape={df.shape}, columns={list(df.columns)}")
        validate_manifest_columns(entry, df)

        out_path = RAW_DIR / f"{key}.csv"
        df.to_csv(out_path, index=False)
        print(f"  saved -> {out_path}")

        missing_cells = int(df.isna().sum().sum())
        summary_rows.append(
            {
                "key": key,
                "rows": len(df),
                "cols": len(df.columns),
                "missing_cells": missing_cells,
                "positive_balance": compute_positive_rate(entry, df),
            }
        )

    if summary_rows:
        print("\n=== Dataset Summary ===")
        summary_df = pd.DataFrame(summary_rows)
        print(summary_df.to_string(index=False))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
