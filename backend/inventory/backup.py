import hashlib
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.db import connections

from .models import AuditLog

# Only names that WE create are accepted, e.g. retailshield_20261204_153000_manual.sqlite3
# This blocks tricks like "../../core/settings.py" (path traversal).
NAME_PATTERN = re.compile(r"retailshield_\d{8}_\d{6}_(manual|daily|prerestore)\.sqlite3")


class BackupError(Exception):
    pass


def is_sqlite():
    """Backups copy the SQLite file. The cloud version uses PostgreSQL instead."""
    return connections["default"].vendor == "sqlite"


CLOUD_MESSAGE = ("The cloud version uses PostgreSQL on Neon, which keeps its own automatic backups "
                 "(restore to any point in time from the Neon dashboard). Backup Now and Restore work "
                 "on the local (laptop) version.")


def backup_dir():
    folder = Path(settings.BACKUP_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def database_path():
    return Path(settings.DATABASES["default"]["NAME"])


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_backup(kind="manual"):
    """Copy the live database into the backup folder and save its fingerprint."""
    if not is_sqlite():
        raise BackupError(CLOUD_MESSAGE)
    name = f"retailshield_{datetime.now():%Y%m%d_%H%M%S}_{kind}.sqlite3"
    target = backup_dir() / name
    if target.exists():
        raise BackupError("A backup was made this same second. Please wait a moment and try again.")

    source = sqlite3.connect(database_path())
    copy = sqlite3.connect(target)
    try:
        source.backup(copy)  # SQLite's safe "online backup"
    finally:
        copy.close()
        source.close()

    checksum = sha256_of(target)
    target.with_suffix(".sha256").write_text(checksum)
    return {"filename": name, "sha256": checksum, "size_kb": round(target.stat().st_size / 1024, 1)}


def find_backup(filename):
    """Turn a file name from the browser into a safe path inside the backup folder."""
    if not NAME_PATTERN.fullmatch(filename or ""):
        raise BackupError("Invalid backup file name.")
    path = backup_dir() / filename
    if not path.exists():
        raise BackupError("Backup file not found.")
    return path


def verify_backup(filename):
    """True if the file still has the same SHA-256 fingerprint as when it was made."""
    path = find_backup(filename)
    saved = path.with_suffix(".sha256")
    if not saved.exists():
        return False
    return sha256_of(path) == saved.read_text().strip()


def list_backups():
    backups = []
    for path in sorted(backup_dir().glob("retailshield_*.sqlite3"), reverse=True):
        kind = path.stem.rsplit("_", 1)[-1]
        backups.append({
            "filename": path.name,
            "kind": kind,
            "created_at": datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "size_kb": round(path.stat().st_size / 1024, 1),
            "verified": verify_backup(path.name),
        })
    return backups


def daily_backup_exists_today():
    today = f"{datetime.now():%Y%m%d}"
    return any(backup_dir().glob(f"retailshield_{today}_*_daily.sqlite3"))


def restore_backup(filename):
    """Put a backup back as the live database. Returns the name of the safety backup."""
    if not is_sqlite():
        raise BackupError(CLOUD_MESSAGE)
    path = find_backup(filename)
    if not verify_backup(filename):
        raise BackupError("Checksum does not match. This backup was changed or damaged, so it was NOT restored.")

    # 1. Safety copy of the data as it is right now (so a restore can be undone)
    safety = create_backup("prerestore")

    # 2. Close Django's open database connections, then copy the backup over the live database
    connections.close_all()
    live = sqlite3.connect(database_path())
    source = sqlite3.connect(path)
    try:
        source.backup(live)
        source.close()

        # 3. Bring back audit log rows that are newer than the backup.
        #    They are copied from the safety copy, with the same id, time, user and IP.
        #    If the user or branch did not exist yet in the old backup, we keep the
        #    username text but leave the link empty (NULL).
        table = AuditLog._meta.db_table
        live.execute("ATTACH DATABASE ? AS current_data", [str(backup_dir() / safety["filename"])])
        live.execute(f"""
            INSERT INTO {table} (id, timestamp, user_id, username, branch_id, action, details, ip_address)
            SELECT id, timestamp,
                   CASE WHEN user_id IN (SELECT id FROM auth_user) THEN user_id END,
                   username,
                   CASE WHEN branch_id IN (SELECT id FROM inventory_branch) THEN branch_id END,
                   action, details, ip_address
            FROM current_data.{table}
            WHERE id NOT IN (SELECT id FROM {table})
        """)
        # 4. STEP 16: passwords and "active" switches are NOT rolled back. They stay as they
        #    are right now, so a restore cannot bring back a stolen password or switch a
        #    blocked attacker's account on again. Everyone also has to log in again.
        live.execute("""
            UPDATE auth_user SET
                password  = (SELECT c.password  FROM current_data.auth_user c WHERE c.id = auth_user.id),
                is_active = (SELECT c.is_active FROM current_data.auth_user c WHERE c.id = auth_user.id)
            WHERE id IN (SELECT id FROM current_data.auth_user)
        """)
        live.execute("DELETE FROM authtoken_token")
        live.commit()
        live.execute("DETACH DATABASE current_data")
    finally:
        live.close()
    return safety["filename"]
