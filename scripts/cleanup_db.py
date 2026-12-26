"""Keep data/forward_testing.db under GitHub's 100 MB file limit.

Deletes signals that were evaluated but NOT executed (was_executed = 0)
and are older than KEEP_DAYS, then compacts the file with VACUUM.
Executed signals, trades, executions, portfolios and snapshots are never touched.

Usage: python scripts/cleanup_db.py [--days 30] [--db data/forward_testing.db]
"""
import argparse
import os
import sqlite3
import sys

GITHUB_LIMIT_BYTES = 100 * 1024 * 1024
WARN_BYTES = 80 * 1024 * 1024


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="data/forward_testing.db")
    parser.add_argument("--days", type=int, default=int(os.environ.get("SIGNALS_KEEP_DAYS", 30)))
    args = parser.parse_args()

    if not os.path.exists(args.db):
        print(f"cleanup_db: {args.db} not found, nothing to do")
        return 0

    before = os.path.getsize(args.db)
    conn = sqlite3.connect(args.db)
    try:
        cur = conn.execute(
            "DELETE FROM signals_log "
            "WHERE was_executed = 0 AND created_at < datetime('now', ?)",
            (f"-{args.days} days",),
        )
        deleted = cur.rowcount
        conn.commit()
        conn.execute("VACUUM")
    finally:
        conn.close()
    after = os.path.getsize(args.db)

    print(
        f"cleanup_db: deleted {deleted} non-executed signals older than {args.days} days; "
        f"{before / 1e6:.1f} MB -> {after / 1e6:.1f} MB"
    )
    if after >= GITHUB_LIMIT_BYTES:
        print("::error::forward_testing.db is still over GitHub's 100 MB limit")
        return 1
    if after >= WARN_BYTES:
        print("::warning::forward_testing.db is over 80 MB; consider lowering SIGNALS_KEEP_DAYS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
