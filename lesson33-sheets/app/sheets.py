from pathlib import Path
from threading import Lock
from time import monotonic
from urllib.parse import quote

import google.auth
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials

from app.knowledge import GOOGLE_RANGE, KnowledgeBase

SCOPE = "https://www.googleapis.com/auth/spreadsheets.readonly"


class SheetsReader:
    def __init__(self, spreadsheet_id: str, key_file: Path | None = None):
        if key_file:
            credentials = Credentials.from_service_account_file(str(key_file), scopes=[SCOPE])
        else:
            credentials, _ = google.auth.default(scopes=[SCOPE])
        self.session = AuthorizedSession(credentials)
        self.url = (
            f"https://sheets.googleapis.com/v4/spreadsheets/{quote(spreadsheet_id, safe='')}"
            f"/values/{quote(GOOGLE_RANGE, safe='')}"
        )
        self.lock = Lock()
        self.cache: KnowledgeBase | None = None
        self.expires_at = 0.0

    def read(self) -> KnowledgeBase:
        with self.lock:
            if self.cache is not None and monotonic() < self.expires_at:
                return self.cache
            response = self.session.get(
                self.url, params={"valueRenderOption": "FORMATTED_VALUE"}, timeout=8.0
            )
            response.raise_for_status()
            catalog = KnowledgeBase(response.json().get("values", []))
            self.cache = catalog
            self.expires_at = monotonic() + 60
            return catalog

    def close(self) -> None:
        self.session.close()
