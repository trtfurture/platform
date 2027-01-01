#!/usr/bin/env python3
"""Prepare the repository's SQLite recovery seed from a Kenya Schools full ZIP.

Usage:
    python scripts/prepare_github_seed.py /path/to/kenya-schools-full-....zip

The resulting database.sqlite and seed_uploads/ must be committed together to
this project's PRIVATE GitHub repository if they contain live customer data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath

BASE = Path(__file__).resolve().parents[1]
MAX_EXPANDED_BYTES = 1_500 * 1024 * 1024
REQUIRED_TABLES = {"schools", "properties", "enquiries"}


def fsync_file(path: Path) -> None:
    with path.open("rb") as handle:
        os.fsync(handle.fileno())


def validate_database(path: Path) -> tuple[int, int]:
    if not path.is_file() or path.stat().st_size < 4096:
        raise ValueError("database.sqlite is missing or too small")
    connection = sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True)
    try:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise ValueError(f"SQLite integrity check failed: {integrity}")
        violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise ValueError(f"SQLite has {len(violations)} foreign-key violations")
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        missing = REQUIRED_TABLES - tables
        if missing:
            raise ValueError("Required tables are missing: " + ", ".join(sorted(missing)))
        row_count = 0
        for table in tables:
            if table.startswith("sqlite_"):
                continue
            row_count += connection.execute(
                f'SELECT COUNT(*) FROM "{table.replace(chr(34), chr(34) * 2)}"'
            ).fetchone()[0]
        return len(tables), row_count
    finally:
        connection.close()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_upload_path(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name:
        raise ValueError(f"Unsafe ZIP member path: {name}")
    if not path.parts or path.parts[0] != "uploads" or len(path.parts) < 2:
        raise ValueError(f"Unexpected ZIP member: {name}")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup_zip", type=Path, help="Full ZIP downloaded from Admin")
    args = parser.parse_args()
    archive_path = args.backup_zip.expanduser().resolve()
    if not archive_path.is_file():
        parser.error(f"Backup ZIP not found: {archive_path}")

    with tempfile.TemporaryDirectory(prefix="kenya-schools-seed-") as temp_name:
        temp = Path(temp_name)
        staged_db = temp / "database.sqlite"
        staged_uploads = temp / "seed_uploads"
        staged_uploads.mkdir()
        total = 0
        media_files = 0
        with zipfile.ZipFile(archive_path, "r") as archive:
            names = set(archive.namelist())
            if "database.sqlite" not in names:
                raise ValueError("This is not a full backup: database.sqlite is missing")
            manifest = json.loads(archive.read("manifest.json").decode("utf-8")) if "manifest.json" in names else {}
            if manifest.get("format") != "kenya-schools-full-archive" or manifest.get("version") != 1:
                raise ValueError("The backup manifest format/version is not recognised")
            for info in archive.infolist():
                if info.is_dir():
                    continue
                total += info.file_size
                if total > MAX_EXPANDED_BYTES:
                    raise ValueError("The expanded backup exceeds the 1.5 GB safety limit")
                if info.filename == "database.sqlite":
                    destination = staged_db
                elif info.filename.startswith("uploads/"):
                    relative = safe_upload_path(info.filename).relative_to("uploads")
                    destination = staged_uploads.joinpath(*relative.parts)
                    media_files += 1
                else:
                    # Source snapshots/reports are not part of the live seed.
                    continue
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info, "r") as source, destination.open("wb") as target:
                    shutil.copyfileobj(source, target, length=1024 * 1024)
                fsync_file(destination)

        table_count, row_count = validate_database(staged_db)
        recorded_hash = manifest.get("database_sha256")
        if recorded_hash and recorded_hash != sha256(staged_db):
            raise ValueError("The database SHA-256 does not match the ZIP manifest")

        live_db = BASE / "database.sqlite"
        live_uploads = BASE / "seed_uploads"
        db_stage = BASE / f".database.sqlite.{os.getpid()}.part"
        uploads_stage = BASE / f".seed_uploads.{os.getpid()}.part"
        previous_uploads = BASE / f".seed_uploads.previous.{int(time.time())}"
        try:
            shutil.copy2(staged_db, db_stage)
            fsync_file(db_stage)
            if uploads_stage.exists():
                shutil.rmtree(uploads_stage)
            shutil.copytree(staged_uploads, uploads_stage)

            # Keep the old media tree until both new paths have been installed.
            had_uploads = live_uploads.exists()
            if had_uploads:
                os.replace(live_uploads, previous_uploads)
            try:
                os.replace(uploads_stage, live_uploads)
                os.replace(db_stage, live_db)
            except Exception:
                if live_uploads.exists():
                    shutil.rmtree(live_uploads, ignore_errors=True)
                if had_uploads and previous_uploads.exists():
                    os.replace(previous_uploads, live_uploads)
                raise
            if previous_uploads.exists():
                shutil.rmtree(previous_uploads)
        finally:
            db_stage.unlink(missing_ok=True)
            if uploads_stage.exists():
                shutil.rmtree(uploads_stage, ignore_errors=True)

    print("GitHub recovery seed prepared.")
    print(f"  Project database: {BASE / 'database.sqlite'}")
    print(f"  Seed media:       {BASE / 'seed_uploads'} ({media_files} files)")
    print(f"  SQLite tables:    {table_count}")
    print(f"  Total rows:       {row_count}")
    print(f"  DB SHA-256:       {sha256(BASE / 'database.sqlite')}")
    print("Commit database.sqlite and seed_uploads/ together to the PRIVATE GitHub repository.")
    print("Do not commit live customer data to a public repository.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
