"""Store the Traefik proxy settings as Home Assistant's confirmed HTTP config.

Home Assistant 2026.8 moved the http settings from YAML to .storage/http. An
imported YAML block is only a trial that reverts after 5 minutes unless an admin
confirms it, which is impossible while the proxy is rejected. Runs before every
start and keeps any other HTTP setting as it is.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from homeassistant.components.http.config import (
    HTTP_STORAGE_SCHEMA,
    STORAGE_MINOR_VERSION,
    STORAGE_VERSION,
)

path = Path(os.environ.get("HA_CONFIG", "/config")) / ".storage" / "http"
proxy = {
    "use_x_forwarded_for": True,
    "trusted_proxies": os.environ["TRUSTED_PROXIES"].split(","),
}

if path.exists():
    store = json.loads(path.read_text())
    stable = store["data"]["stable"]
else:
    store = {"version": STORAGE_VERSION, "minor_version": STORAGE_MINOR_VERSION, "key": "http"}
    stable = {
        **HTTP_STORAGE_SCHEMA({}),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "error": None,
        "error_message": None,
    }

stable.update(proxy)
store["data"] = {"stable": stable, "pending": None, "yaml_migration_done": True}

path.parent.mkdir(exist_ok=True)
tmp = path.with_suffix(".tmp")
tmp.write_text(json.dumps(store, indent=2))
tmp.chmod(0o600)
tmp.replace(path)
print(f"trusted proxies: {proxy['trusted_proxies']}")
