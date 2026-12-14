"""Archive the Open WebUI data directory: accounts, chats, uploads and vectors."""
import os
import shutil
import sqlite3
import tarfile
import tempfile
import time

DATA = "/app/backend/data"
DEST = os.environ.get("BACKUP_DIR", "/backup")
KEEP = int(os.environ.get("BACKUP_KEEP", "14"))
DATABASES = ["webui.db", "vector_db/chroma.sqlite3"]

with tempfile.TemporaryDirectory() as staging:
    copy = os.path.join(staging, "data")
    skip = shutil.ignore_patterns("cache", "*.db", "*.sqlite3", "*-wal", "*-shm", "*-journal")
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

    final = os.path.join(DEST, time.strftime("open-webui-%Y%m%d-%H%M%S.tar.gz"))
    os.umask(0o077)
    with tarfile.open(final + ".part", "w:gz") as archive:
        archive.add(copy, arcname="data")
    os.replace(final + ".part", final)

old = sorted(f for f in os.listdir(DEST) if f.startswith("open-webui-") and f.endswith(".tar.gz"))[:-KEEP]
for name in old:
    os.remove(os.path.join(DEST, name))
print(f"wrote {final} ({os.path.getsize(final)} bytes), removed {len(old)} old")
