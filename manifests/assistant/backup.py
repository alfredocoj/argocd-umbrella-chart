"""Archive an application data directory, with consistent SQLite copies.

Defaults are for Open WebUI (accounts, chats, uploads and vectors).
"""
import os
import shutil
import sqlite3
import tarfile
import tempfile
import time

DATA = os.environ.get("BACKUP_DATA", "/app/backend/data")
NAME = os.environ.get("BACKUP_NAME", "open-webui")
DEST = os.environ.get("BACKUP_DIR", "/backup")
KEEP = int(os.environ.get("BACKUP_KEEP", "14"))
DATABASES = os.environ.get("BACKUP_DBS", "webui.db,vector_db/chroma.sqlite3").split(",")

with tempfile.TemporaryDirectory() as staging:
    copy = os.path.join(staging, "data")
    skip = shutil.ignore_patterns("cache", "deps", "tts", "*.db", "*.sqlite3", "*-wal", "*-shm", "*-journal", "*.log*")
    shutil.copytree(DATA, copy, ignore=skip)
    for name in DATABASES:
        # The backup API gives a consistent copy while the application writes.
        source = sqlite3.connect(os.path.join(DATA, name))
        target = sqlite3.connect(os.path.join(copy, name))
        source.backup(target)
        check = target.execute("pragma integrity_check").fetchone()[0]
        source.close()
        target.close()
        if check != "ok":
            raise SystemExit(f"{name}: integrity check failed: {check}")

    final = os.path.join(DEST, time.strftime(NAME + "-%Y%m%d-%H%M%S.tar.gz"))
    os.umask(0o077)
    with tarfile.open(final + ".part", "w:gz") as archive:
        archive.add(copy, arcname="data")
    os.replace(final + ".part", final)

old = sorted(f for f in os.listdir(DEST) if f.startswith(NAME + "-") and f.endswith(".tar.gz"))[:-KEEP]
for name in old:
    os.remove(os.path.join(DEST, name))
print(f"wrote {final} ({os.path.getsize(final)} bytes), removed {len(old)} old")
