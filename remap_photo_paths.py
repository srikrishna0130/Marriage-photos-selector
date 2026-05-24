"""Remap photo paths in the DB from one root directory to another.

One-off helper used when a session's source photo directory has moved on disk.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from models.database import get_db  # noqa: E402

OLD = r"C:\Users\srikr\OneDrive\Documents\Marriage\Marriage Photos"
NEW = r"C:\Users\srikr\Documents\personal\Marriage\Marriage Photos"


def main() -> int:
    conn = get_db()

    # Inspect
    sessions = conn.execute("SELECT id, name, photo_dir FROM sessions").fetchall()
    print("Sessions:")
    for s in sessions:
        print(f"  {s['id']}  name={s['name']!r}  photo_dir={s['photo_dir']}")

    total = conn.execute("SELECT COUNT(*) FROM photos").fetchone()[0]
    affected = conn.execute(
        "SELECT COUNT(*) FROM photos WHERE file_path LIKE ?",
        (OLD + "%",),
    ).fetchone()[0]
    print(f"Photos total: {total}; matching old prefix: {affected}")

    sample = conn.execute("SELECT file_path FROM photos LIMIT 1").fetchone()
    if sample is None:
        print("No photos to update.")
        return 0
    sample_old = sample["file_path"]
    sample_new = sample_old.replace(OLD, NEW)
    print(f"Sample: {sample_old}")
    print(f"  -> {sample_new}")
    print(f"  exists: {os.path.exists(sample_new)}")

    if not os.path.exists(sample_new):
        print("ABORT: target file does not exist. Refusing to update.")
        return 1

    # Update photo paths
    cur = conn.execute(
        "UPDATE photos SET file_path = REPLACE(file_path, ?, ?) WHERE file_path LIKE ?",
        (OLD, NEW, OLD + "%"),
    )
    print(f"Updated {cur.rowcount} photo rows")

    # Update session photo_dir
    cur2 = conn.execute(
        "UPDATE sessions SET photo_dir = ? WHERE photo_dir = ?",
        (NEW, OLD),
    )
    print(f"Updated {cur2.rowcount} session rows")

    conn.commit()
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
