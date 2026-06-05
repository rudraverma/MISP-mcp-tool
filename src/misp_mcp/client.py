"""Async MISP REST API client — works with any MISP deployment."""

import os
from typing import Any

import httpx


class MISPError(Exception):
    def __init__(self, message: str, status_code: int = 0):
        super().__init__(message)
        self.status_code = status_code


class MISPClient:
    def __init__(self):
        self.url = os.environ.get("MISP_URL", "").rstrip("/")
        self.api_key = os.environ.get("MISP_API_KEY", "")
        verify_env = os.environ.get("MISP_VERIFY_SSL", "false").lower()
        self.verify_ssl = verify_env in ("1", "true", "yes")

        if not self.url:
            raise MISPError(
                "MISP_URL is not set. Add it to your .env file or MCP server environment config."
            )
        if not self.api_key:
            raise MISPError(
                "MISP_API_KEY is not set. Add it to your .env file or MCP server environment config."
            )

    @property
    def _headers(self) -> dict:
        return {
            "Authorization": self.api_key,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    async def _request(self, method: str, path: str, data: Any = None) -> Any:
        url = f"{self.url}{path}"
        try:
            async with httpx.AsyncClient(verify=self.verify_ssl, timeout=60.0) as http:
                response = await http.request(
                    method,
                    url,
                    headers=self._headers,
                    json=data,
                )

            if response.status_code == 401:
                raise MISPError(
                    "Authentication failed — check MISP_API_KEY is correct and the key has not expired.",
                    401,
                )
            if response.status_code == 403:
                raise MISPError(
                    "Forbidden — the API key lacks the required permissions for this operation.",
                    403,
                )
            if response.status_code == 404:
                raise MISPError(f"Not found — {path} returned 404.", 404)
            if response.status_code >= 400:
                try:
                    detail = response.json()
                    msg = detail.get("message") or detail.get("errors") or str(detail)
                except Exception:
                    msg = response.text[:400]
                raise MISPError(
                    f"MISP returned HTTP {response.status_code}: {msg}",
                    response.status_code,
                )

            # Handle empty responses gracefully
            if not response.content:
                return {"message": "OK"}

            return response.json()

        except httpx.ConnectError:
            raise MISPError(
                f"Cannot connect to MISP at {self.url}. "
                "Verify MISP_URL is reachable and the instance is running."
            )
        except httpx.TimeoutException:
            raise MISPError(
                f"Request to {path} timed out after 60s. "
                "The MISP instance may be under load or the operation is long-running."
            )
        except MISPError:
            raise
        except Exception as exc:
            raise MISPError(f"Unexpected error calling {path}: {exc}")

    async def get(self, path: str) -> Any:
        return await self._request("GET", path)

    async def post(self, path: str, data: Any = None) -> Any:
        return await self._request("POST", path, data or {})

    async def delete(self, path: str) -> Any:
        return await self._request("DELETE", path)
