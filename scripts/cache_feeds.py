"""
MISP Feed Cache Scheduler
Triggers feed caching on the MISP instance every run.
Designed to be called by Windows Task Scheduler or any external cron.

Config via environment variables or .env file:
  MISP_URL        e.g. https://10.200.200.12
  MISP_API_KEY    your MISP API key
  MISP_VERIFY_SSL true | false (default: false)
"""
import asyncio
import logging
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

# Load .env from script directory or project root
load_dotenv(Path(__file__).parent.parent / ".env")
load_dotenv(Path(__file__).parent / ".env")

MISP_URL   = os.environ.get("MISP_URL", "").rstrip("/")
MISP_KEY   = os.environ.get("MISP_API_KEY", "")
VERIFY_SSL = os.environ.get("MISP_VERIFY_SSL", "false").lower() in ("1", "true", "yes")
LOG_FILE   = Path(__file__).parent / "cache_feeds.log"

if not MISP_URL or not MISP_KEY:
    print("ERROR: MISP_URL and MISP_API_KEY must be set in environment or .env file")
    sys.exit(1)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(__name__)

HEADERS = {
    "Authorization": MISP_KEY,
    "Accept": "application/json",
    "Content-Type": "application/json",
}


async def run():
    log.info("=== MISP Feed Cache Run Started ===")
    try:
        async with httpx.AsyncClient(verify=VERIFY_SSL, timeout=30) as client:

            # 1. Check workers are alive before triggering
            wr = await client.get(f"{MISP_URL}/servers/getWorkers", headers=HEADERS)
            if wr.status_code != 200:
                log.error(f"Worker check failed (HTTP {wr.status_code}) — aborting cache run")
                return

            workers = wr.json()
            cache_ok = workers.get("cache", {}).get("ok", False)
            if not cache_ok:
                log.warning("Cache workers not healthy — triggering worker restart")
                await client.post(f"{MISP_URL}/servers/restartWorkers", headers=HEADERS, json={})
                await asyncio.sleep(5)

            # 2. Trigger cache for all enabled feeds
            cr = await client.get(f"{MISP_URL}/feeds/cacheFeeds/all", headers=HEADERS)
            if cr.status_code == 200:
                log.info("Feed caching job triggered successfully")
            else:
                log.error(f"Cache trigger failed (HTTP {cr.status_code}): {cr.text[:200]}")

    except httpx.ConnectError:
        log.error(f"Cannot connect to MISP at {MISP_URL} — is the instance running?")
    except Exception as exc:
        log.exception(f"Unexpected error: {exc}")

    log.info("=== MISP Feed Cache Run Complete ===\n")


if __name__ == "__main__":
    asyncio.run(run())
