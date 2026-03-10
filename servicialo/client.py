"""ServicialoClient — async HTTP client for the Servicialo protocol.

Provides two access modes:
  - Discovery mode (no credentials): public tools only
  - Authenticated mode (API key + org ID): all 20 tools

Uses httpx for async HTTP. Phase namespaces are lazily initialized.
"""

from __future__ import annotations

from typing import Any

import httpx

from .exceptions import (
    AuthenticationError,
    AuthorizationError,
    ServicialoError,
)
from .lifecycle import (
    Closing,
    Commitment,
    Discovery,
    LifecyclePhase,
    Understanding,
    Verification,
)


class ServicialoClient:
    """Async client for the Servicialo protocol.

    Usage::

        async with ServicialoClient("https://api.example.com", api_key="sk-...") as client:
            orgs = await client.discovery.search_registry("health")
    """

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        *,
        org_id: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.org_id = org_id
        self._http = httpx.AsyncClient(base_url=self.base_url, timeout=timeout)

        # Phase namespaces
        self.discovery = Discovery(self)
        self.understanding = Understanding(self)
        self.commitment = Commitment(self)
        self.lifecycle = LifecyclePhase(self)
        self.verification = Verification(self)
        self.closing = Closing(self)

    # -- Context manager -------------------------------------------------------

    async def __aenter__(self) -> ServicialoClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._http.aclose()

    # -- Auth headers ----------------------------------------------------------

    def _auth_headers(self) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        if self.org_id:
            headers["X-Organization-Id"] = self.org_id
        return headers

    # -- Internal HTTP helpers -------------------------------------------------

    def _org_path(self, path: str) -> str:
        """Prepend organization prefix for authenticated endpoints."""
        if self.org_id:
            return f"/api/organizations/{self.org_id}{path}"
        return path

    @staticmethod
    def _raise_for_status(response: httpx.Response, *, method: str, path: str) -> None:
        if response.is_success:
            return
        status = response.status_code
        body = response.text
        if status == 401:
            raise AuthenticationError(
                f"Authentication failed: {method} {path}", status_code=status, body=body,
            )
        if status == 403:
            raise AuthorizationError(
                f"Insufficient permissions: {method} {path}", status_code=status, body=body,
            )
        raise ServicialoError(
            f"HTTP {status} on {method} {path}: {body}", status_code=status, body=body,
        )

    # -- Public (no-auth) requests ---------------------------------------------

    async def _pub_get(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        """GET without auth (discovery mode). Falls back to auth if 401."""
        cleaned = {k: v for k, v in (params or {}).items() if v is not None}
        resp = await self._http.get(path, params=cleaned)
        if resp.status_code == 401 and self.api_key:
            resp = await self._http.get(path, params=cleaned, headers=self._auth_headers())
        self._raise_for_status(resp, method="GET", path=path)
        return resp.json()

    # -- Authenticated requests ------------------------------------------------

    async def _get(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        cleaned = {k: v for k, v in (params or {}).items() if v is not None}
        resp = await self._http.get(
            self._org_path(path), params=cleaned, headers=self._auth_headers(),
        )
        self._raise_for_status(resp, method="GET", path=path)
        return resp.json()

    async def _post(self, path: str, *, body: dict[str, Any] | None = None) -> Any:
        resp = await self._http.post(
            self._org_path(path), json=body, headers=self._auth_headers(),
        )
        self._raise_for_status(resp, method="POST", path=path)
        return resp.json()

    async def _put(self, path: str, *, body: dict[str, Any] | None = None) -> Any:
        resp = await self._http.put(
            self._org_path(path), json=body, headers=self._auth_headers(),
        )
        self._raise_for_status(resp, method="PUT", path=path)
        return resp.json()

    async def _patch(self, path: str, *, body: dict[str, Any] | None = None) -> Any:
        resp = await self._http.patch(
            self._org_path(path), json=body, headers=self._auth_headers(),
        )
        self._raise_for_status(resp, method="PATCH", path=path)
        return resp.json()

    async def _delete(self, path: str) -> Any:
        resp = await self._http.delete(
            self._org_path(path), headers=self._auth_headers(),
        )
        self._raise_for_status(resp, method="DELETE", path=path)
        if resp.status_code == 204:
            return None
        return resp.json()
