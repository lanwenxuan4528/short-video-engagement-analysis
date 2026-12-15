"""Run the SQL analysis in one consistent snapshot and export Excel-ready CSV."""
import csv
import io
import json
import re
import tempfile

from data_import import OUT, ROOT, RANDOM, mysql


def main():
    queries = []
    for path in sorted((ROOT / "sql").glob("0[3-7]_*.sql")):
        parts = re.split(r"^-- result: ([a-z_]+)\s*$",
                         path.read_text(encoding="utf-8"), flags=re.MULTILINE)
        queries.extend(zip(parts[1::2], parts[2::2]))
    if not queries:
        raise RuntimeError("No named SQL queries found.")
    sql = (
        "SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;\n"
        "START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY;\n"
        "SELECT '__result__', 'database_version';\n"
        "SELECT VERSION() AS mysql_version;\n"
    )
    for name, query in queries:
        sql += f"SELECT '__result__', '{name}';\n{query}\n"
    sql += "COMMIT;\n"

    output = mysql(sql, database=True)
    results = {}
    name = None
    for row in csv.reader(io.StringIO(output), delimiter="\t", quoting=csv.QUOTE_NONE):
        if len(row) == 2 and row[0] == "__result__":
            name = row[1]
            results[name] = []
        else:
            results[name].append(row)
    manifest = results["import_manifest"]
    quality = dict(zip(*results["quality"], strict=True))
    expected = ["database_version", *(name for name, _ in queries)]
    if list(results) != expected or any(not rows for rows in results.values()):
        raise RuntimeError("SQL output does not match the expected result sets.")
    if len(manifest) != 2 or int(manifest[1][2]) != int(quality["raw_n"]):
        raise RuntimeError("Database row count and import manifest disagree.")
    audit_path = OUT / "csv_audit.json"
    if audit_path.exists():
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        if audit[RANDOM]["sha256"] != manifest[1][1]:
            raise RuntimeError("Local audit hash differs from the imported snapshot.")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        from pathlib import Path
        for name, rows in results.items():
            path = Path(folder) / f"{name}.csv"
            with path.open("w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.writer(handle)
                writer.writerow(rows[0])
                writer.writerows(["" if value == "NULL" else value for value in row]
                                 for row in rows[1:])
            path.replace(OUT / path.name)


if __name__ == "__main__":
    main()
