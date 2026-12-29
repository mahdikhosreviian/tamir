"""Tamir DB/media backup + restore.

Usage (from backend/ with venv python):
    python backup.py                # SQLite: db.sqlite3 | Postgres: pg_dump (-Fc)
    python backup.py --keep 14      # keep last 14 backups (default 7)
    python backup.py --restore backups/20261012-120000   # restore (backs up current first)

Backup format: SQLite -> db.sqlite3, Postgres -> db.dump (custom format).
Postgres mode is selected by DB_ENGINE=postgres (same env as Django settings;
backend/.env is loaded automatically). Restore Postgres with the service
stopped (pg_restore --clean). Backups live in backend/backups/ (gitignored).
"""

import argparse
import datetime
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dotenv is a production dependency
    load_dotenv = None

BASE_DIR = Path(__file__).resolve().parent
if load_dotenv:
    load_dotenv(BASE_DIR / ".env", override=False)

DB = BASE_DIR / "db.sqlite3"
MEDIA = BASE_DIR / "media"
BACKUP_ROOT = BASE_DIR / "backups"


def _use_postgres():
    return os.environ.get("DB_ENGINE", "").lower() in ("postgres", "postgresql")


def _pg_env():
    env = os.environ.copy()
    if os.environ.get("DB_PASSWORD"):
        env["PGPASSWORD"] = os.environ["DB_PASSWORD"]
    return env


def _pg_args():
    return [
        "-h", os.environ.get("DB_HOST", "127.0.0.1"),
        "-p", os.environ.get("DB_PORT", "5432"),
        "-U", os.environ.get("DB_USER", "tamir"),
        "-d", os.environ.get("DB_NAME", "tamir"),
    ]


def _stamp():
    return datetime.datetime.now().strftime("%Y%m%d-%H%M%S")


def backup(keep=7):
    BACKUP_ROOT.mkdir(exist_ok=True)
    dest = BACKUP_ROOT / _stamp()
    dest.mkdir()
    if _use_postgres():
        subprocess.run(
            ["pg_dump", "-Fc", *_pg_args(), "-f", str(dest / "db.dump")],
            check=True,
            env=_pg_env(),
        )
    elif DB.exists():
        # Online-safe SQLite copy via backup API (falls back to file copy).
        try:
            src = sqlite3.connect(str(DB))
            dst = sqlite3.connect(str(dest / "db.sqlite3"))
            src.backup(dst)
            dst.close()
            src.close()
        except Exception:
            shutil.copy2(DB, dest / "db.sqlite3")
    if MEDIA.exists():
        shutil.copytree(MEDIA, dest / "media")
    # Retention: keep newest `keep` dirs.
    olds = sorted([d for d in BACKUP_ROOT.iterdir() if d.is_dir()])[: -keep or None]
    for d in olds:
        shutil.rmtree(d, ignore_errors=True)
    print(f"backup -> {dest}")
    return dest


def restore(name):
    src = BACKUP_ROOT / Path(name).name
    if not src.is_dir():
        print(f"backup not found: {src}", file=sys.stderr)
        raise SystemExit(1)
    print("saving current state first...")
    backup()
    if (src / "db.dump").exists():
        subprocess.run(
            ["pg_restore", "--clean", "--if-exists", *_pg_args(), str(src / "db.dump")],
            check=True,
            env=_pg_env(),
        )
    elif (src / "db.sqlite3").exists():
        shutil.copy2(src / "db.sqlite3", DB)
    if (src / "media").exists():
        if MEDIA.exists():
            shutil.rmtree(MEDIA)
        shutil.copytree(src / "media", MEDIA)
    print(f"restored from {src}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", type=int, default=7)
    ap.add_argument("--restore", default="")
    args = ap.parse_args()
    if args.restore:
        restore(args.restore)
    else:
        backup(keep=args.keep)
