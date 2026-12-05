
import json
import time
from datetime import datetime, timezone
from urllib.request import Request, urlopen

CISA_KEV_URL = (
    "https://www.cisa.gov/sites/default/files/"
    "feeds/known_exploited_vulnerabilities.json"
)

CACHE_SECONDS = 3600

_cache = {
    "data": None,
    "fetched_at": 0
}


def get_cisa_threats(limit=20):
    if not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    now = time.time()

    if (
        _cache["data"] is None
        or now - _cache["fetched_at"] >= CACHE_SECONDS
    ):
        request = Request(
            CISA_KEV_URL,
            headers={
                "User-Agent": "CyberTwinAI/2.0"
            }
        )

        with urlopen(request, timeout=15) as response:
            if response.status != 200:
                raise RuntimeError("CISA feed unavailable")

            # Prevent unexpectedly large downloads.
            raw = response.read(10_000_001)

            if len(raw) > 10_000_000:
                raise ValueError("CISA feed too large")

            data = json.loads(raw.decode("utf-8"))

        if not isinstance(data, dict):
            raise ValueError("Invalid CISA response")

        vulnerabilities = data.get("vulnerabilities")

        if not isinstance(vulnerabilities, list):
            raise ValueError("Missing vulnerability catalogue")

        _cache["data"] = data
        _cache["fetched_at"] = now

    catalogue = _cache["data"]

    vulnerabilities = sorted(
        catalogue["vulnerabilities"],
        key=lambda item: item.get("dateAdded", ""),
        reverse=True
    )

    return {
        "source": "CISA Known Exploited Vulnerabilities",
        "catalog_version": catalogue.get("catalogVersion"),
        "catalog_date": catalogue.get("dateReleased"),
        "retrieved_at": datetime.fromtimestamp(
            _cache["fetched_at"],
            timezone.utc
        ).isoformat(),
        "total_vulnerabilities": len(vulnerabilities),
        "count": min(limit, len(vulnerabilities)),
        "vulnerabilities": vulnerabilities[:limit]
    }
