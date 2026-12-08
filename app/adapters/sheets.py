import asyncio
import logging
from pathlib import Path
from time import monotonic
from urllib.parse import quote

import google.auth
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials
from requests import RequestException

from app.adapters.catalog_rows import GOOGLE_RANGE, parse_catalog
from app.application.ask import CatalogUnavailable
from app.domain.catalog import Catalog

SCOPE = "https://www.googleapis.com/auth/spreadsheets.readonly"
CACHE_TTL = 60
FAILURE_COOLDOWN = 5
logger = logging.getLogger(__name__)


class SheetsCatalog:
    def __init__(self, spreadsheet_id: str, key_file: Path | None = None):
        if key_file:
            credentials = Credentials.from_service_account_file(str(key_file), scopes=[SCOPE])
        else:
            credentials, _ = google.auth.default(scopes=[SCOPE])
        self._session = AuthorizedSession(credentials, refresh_timeout=8)
        self._url = (
            f"https://sheets.googleapis.com/v4/spreadsheets/{quote(spreadsheet_id, safe='')}"
            f"/values/{quote(GOOGLE_RANGE, safe='')}"
        )
        self._catalog: Catalog | None = None
        self._expires_at = 0.0
        self._retry_at = 0.0
        self._refresh_task: asyncio.Task[Catalog | None] | None = None

    async def get(self) -> Catalog:
        now = monotonic()
        if self._catalog is not None and now < self._expires_at:
            return self._catalog
        if now < self._retry_at:
            raise CatalogUnavailable
        if self._refresh_task is None:
            self._refresh_task = asyncio.create_task(self._refresh())
        catalog = await asyncio.shield(self._refresh_task)
        if catalog is None:
            raise CatalogUnavailable
        return catalog

    def _read(self) -> Catalog:
        response = self._session.get(
            self._url,
            params={"valueRenderOption": "FORMATTED_VALUE"},
            timeout=(3, 8),
            max_allowed_time=14,
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise TypeError("Unexpected Sheets response.")
        return parse_catalog(payload.get("values"))

    async def _refresh(self) -> Catalog | None:
        try:
            self._catalog = await asyncio.to_thread(self._read)
            self._expires_at = monotonic() + CACHE_TTL
            return self._catalog
        except (GoogleAuthError, RequestException, TypeError, ValueError) as exc:
            logger.warning("FAQ Google Sheets refresh failed: %s", type(exc).__name__)
            self._retry_at = monotonic() + FAILURE_COOLDOWN
            return None
        finally:
            self._refresh_task = None

    async def close(self) -> None:
        if self._refresh_task is not None:
            await asyncio.shield(self._refresh_task)
        await asyncio.to_thread(self._session.close)
