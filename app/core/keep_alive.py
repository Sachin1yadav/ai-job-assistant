"""Self-ping so Render's free instance doesn't spin down after 15 minutes without traffic.

Render sets RENDER_EXTERNAL_URL automatically; elsewhere this is a no-op.
"""

import logging
import threading
import time
import urllib.request

from app.core.config import settings

log = logging.getLogger(__name__)
INTERVAL_SECONDS = 10 * 60


def _loop(url: str) -> None:
    while True:
        time.sleep(INTERVAL_SECONDS)
        try:
            urllib.request.urlopen(url, timeout=30).close()
        except OSError as e:
            log.warning("Keep-alive ping failed: %s", e)


def start_keep_alive() -> None:
    if not settings.RENDER_EXTERNAL_URL:
        return
    url = settings.RENDER_EXTERNAL_URL.rstrip("/") + "/ping"
    threading.Thread(target=_loop, args=(url,), daemon=True, name="keep-alive").start()
    log.info("Keep-alive pinging %s every %d min", url, INTERVAL_SECONDS // 60)
