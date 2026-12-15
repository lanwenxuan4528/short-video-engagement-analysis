"""Audit the release files and replace the MySQL snapshot atomically."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
RANDOM = "log_random_4_22_to_5_08_pure.csv"
RELEASE_FILES = (
    RANDOM, "log_standard_4_08_to_4_21_pure.csv",
    "log_standard_4_22_to_5_08_pure.csv", "user_features_pure.csv",
    "video_features_basic_pure.csv", "video_features_statistic_pure.csv",
)
FIELDS = (
    "user_id video_id date hourmin time_ms is_click is_like is_follow "
    "is_comment is_forward is_hate long_view play_time_ms duration_ms "
    "profile_stay_time comment_stay_time is_profile_enter is_rand tab"
).split()


def mysql(sql, *, database=False, load_directory=None):
    executable = os.getenv("KUAIRAND_MYSQL_EXE") or shutil.which("mysql")
    if not executable:
        raise RuntimeError("Set KUAIRAND_MYSQL_EXE to the MySQL 8 client path.")
    args = [executable]
    login_path = os.getenv("KUAIRAND_MYSQL_LOGIN_PATH")
    if login_path:
        args.append(f"--login-path={login_path}")
    for option, key in (
        ("host", "HOST"), ("port", "PORT"), ("user", "USER"),
        ("protocol", "PROTOCOL"), ("shared-memory-base-name", "SHARED_MEMORY"),
    ):
        value = os.getenv(f"KUAIRAND_MYSQL_{key}")
        if value:
            args.append(f"--{option}={value}")
    args.extend(["--batch", "--default-character-set=utf8mb4", "--local-infile=0"])
    if database:
        args.append("--database=kuairand_analysis")
    if load_directory is not None:
        args.append(f"--load-data-local-dir={load_directory}")
    result = subprocess.run(args, input=sql.encode("utf-8"), capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace").strip())
    return result.stdout.decode("utf-8")


def audit(raw):
    inventory = {}
    for name in RELEASE_FILES:
        path = raw / name
        with path.open("rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()
        rows = 0
        columns = {}
        unique_keys = set()
        exact_duplicates = None
        for chunk in pd.read_csv(path, chunksize=100_000, low_memory=False):
            rows += len(chunk)
            for column, values in chunk.items():
                info = columns.setdefault(column, {
                    "inferred_types": [], "missing": 0,
                    "unknown_literal": 0, "minus_one": 0,
                })
                dtype = str(values.dtype)
                if dtype not in info["inferred_types"]:
                    info["inferred_types"].append(dtype)
                info["missing"] += int(values.isna().sum())
                info["unknown_literal"] += int(values.eq("UNKNOWN").sum())
                info["minus_one"] += int(values.eq(-1).sum() + values.eq("-1").sum())
            if not name.startswith("log_"):
                unique_keys.update(chunk.iloc[:, 0].dropna())
        if name == RANDOM:
            random_frame = pd.read_csv(path, dtype="int64")
            if list(random_frame.columns) != FIELDS:
                raise ValueError("Unexpected random-log columns or order.")
            exact_duplicates = int(random_frame.duplicated().sum())
            local_time = pd.to_datetime(random_frame.time_ms, unit="ms", utc=True)
            local_time = local_time.dt.tz_convert("Asia/Shanghai").dt
            random_checks = {
                "date_mismatches_asia_shanghai": int(
                    (local_time.strftime("%Y%m%d").astype(int) != random_frame.date).sum()
                ),
                "hourmin_mismatches_asia_shanghai": int(
                    (local_time.strftime("%H%M").astype(int) != random_frame.hourmin).sum()
                ),
                "hour_bucket_mismatches_asia_shanghai": int(
                    (local_time.hour * 100 != random_frame.hourmin).sum()
                ),
                "flag_values": {
                    col: sorted(map(int, random_frame[col].unique()))
                    for col in FIELDS if col.startswith("is_") or col == "long_view"
                },
            }
            for col in FIELDS:
                columns[col]["min"] = int(random_frame[col].min())
                columns[col]["max"] = int(random_frame[col].max())
        inventory[name] = {
            "rows": rows, "bytes": path.stat().st_size, "sha256": digest,
            "columns": columns, "distinct_feature_keys": len(unique_keys) or None,
            "exact_duplicate_rows": exact_duplicates,
        }
        if name == RANDOM:
            inventory[name]["random_checks"] = random_checks
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "csv_audit.json").write_text(
        json.dumps(inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return inventory


def import_random(raw, inventory):
    for script in ("01_create_database.sql", "02_create_tables.sql"):
        mysql((ROOT / "sql" / script).read_text(encoding="utf-8"))
    file = (raw / RANDOM).as_posix()
    # Disallow characters that could change the SQL path literal or line layout.
    if re.search(r"['\r\n\\]", file):
        raise ValueError("Use a raw-data path without quotes or line breaks.")
    info = inventory[RANDOM]
    rows = info["rows"]
    sha = info["sha256"]
    with (raw / RANDOM).open("rb") as handle:
        terminator = r"\r\n" if handle.readline().endswith(b"\r\n") else r"\n"
    columns = ", ".join(f"\x60{name}\x60" for name in FIELDS)
    sql = f"""
CREATE TEMPORARY TABLE staged LIKE random_exposure;
ALTER TABLE staged MODIFY source_row INT UNSIGNED NOT NULL AUTO_INCREMENT;
CREATE TEMPORARY TABLE validation_guard (passed INT NOT NULL CHECK (passed = 1));
LOAD DATA LOCAL INFILE '{file}' INTO TABLE staged CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' LINES TERMINATED BY '{terminator}' IGNORE 1 LINES
({columns});
GET DIAGNOSTICS @issues = NUMBER, @loaded = ROW_COUNT;
INSERT INTO validation_guard VALUES (@issues = 0 AND @loaded = {rows}
                                  AND @loaded > 0);
INSERT INTO validation_guard SELECT GET_LOCK('kuairand_analysis.import', 60);
START TRANSACTION;
DELETE FROM random_exposure;
INSERT INTO random_exposure SELECT * FROM staged ORDER BY source_row;
DELETE FROM import_manifest;
INSERT INTO import_manifest (id, source_name, source_sha256, records)
VALUES (1, '{RANDOM}', '{sha}', {rows});
COMMIT;
SELECT RELEASE_LOCK('kuairand_analysis.import') AS import_lock_released;
SELECT COUNT(*) AS committed_rows FROM random_exposure;
"""
    print(mysql(sql, database=True, load_directory=raw), end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=os.getenv("KUAIRAND_RAW_DIR"))
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    if args.raw_dir is None:
        parser.error("Provide --raw-dir or KUAIRAND_RAW_DIR.")
    raw = args.raw_dir.resolve(strict=True)
    inventory = audit(raw)
    for name, info in inventory.items():
        print(f"{name}: {info['rows']:,} rows, {len(info['columns'])} fields")
    if not args.audit_only:
        import_random(raw, inventory)


if __name__ == "__main__":
    main()
