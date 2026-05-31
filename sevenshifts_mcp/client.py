"""7shifts API v2 async client for the sevenshifts-mcp project."""

from __future__ import annotations

import os
from typing import Any

import httpx

BASE_URL = os.getenv("SEVENSHIFTS_API_BASE", "https://api.7shifts.com/v2")


class SevenShiftsAPIError(Exception):
    """Raised when the 7shifts API returns an error response."""

    def __init__(self, status_code: int, message: str, response_data: Any = None):
        self.status_code = status_code
        self.message = message
        self.response_data = response_data
        super().__init__(f"[{status_code}] {message}")


class SevenShiftsClient:
    """Async client for the 7shifts API v2.

    Handles Bearer token authentication and provides methods for all
    supported API endpoints.
    """

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        """Initialize the client.

        Args:
            api_key: 7shifts API token. Falls back to SEVENSHIFTS_API_KEY env var.
            base_url: Override for the API base URL. Falls back to SEVENSHIFTS_API_BASE
                or the default 7shifts v2 endpoint.
        """
        self.api_key = api_key or os.getenv("SEVENSHIFTS_API_KEY", "")
        if not self.api_key:
            raise ValueError(
                "API key must be provided or set via SEVENSHIFTS_API_KEY env var."
            )
        self.base_url = (base_url or os.getenv("SEVENSHIFTS_API_BASE", BASE_URL)).rstrip(
            "/"
        )
        self._client: httpx.AsyncClient | None = None

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=self._headers(),
                timeout=httpx.Timeout(60.0),
            )
        return self._client

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        client = await self._get_client()
        try:
            response = await client.request(
                method=method,
                url=path,
                params=params,
                json=json,
            )
        except httpx.TimeoutException as exc:
            raise SevenShiftsAPIError(
                status_code=504,
                message="Request timed out after 60 seconds.",
            ) from exc
        except httpx.HTTPError as exc:
            raise SevenShiftsAPIError(
                status_code=0,
                message=f"HTTP error: {exc}",
            ) from exc

        if response.status_code >= 400:
            try:
                error_body = response.json()
                error_message = error_body.get(
                    "message", error_body.get("error", str(error_body))
                )
            except Exception:
                error_message = response.text or "Unknown error"
            raise SevenShiftsAPIError(
                status_code=response.status_code,
                message=error_message,
                response_data=response.text,
            )

        if response.text:
            return response.json()
        return {}

    # -------------------------------------------------------------------------
    # Company
    # -------------------------------------------------------------------------

    async def get_company(self) -> dict[str, Any]:
        """Fetch the operator's company metadata.

        Returns:
            Company object with id, name, and other metadata.
        """
        return await self._request("GET", "/company")

    # -------------------------------------------------------------------------
    # Locations
    # -------------------------------------------------------------------------

    async def list_locations(self) -> dict[str, Any]:
        """List all locations for the company.

        Returns:
            Response containing a list of location objects.
        """
        return await self._request("GET", "/locations")

    # -------------------------------------------------------------------------
    # Departments
    # -------------------------------------------------------------------------

    async def list_departments(self) -> dict[str, Any]:
        """List all departments for the company.

        Returns:
            Response containing a list of department objects.
        """
        return await self._request("GET", "/departments")

    # -------------------------------------------------------------------------
    # Users
    # -------------------------------------------------------------------------

    async def list_users(self, limit: int = 50) -> dict[str, Any]:
        """List users for the company.

        Args:
            limit: Maximum number of users to return (default 50).

        Returns:
            Response containing a list of user objects.
        """
        return await self._request("GET", "/users", params={"limit": limit})

    async def get_user(self, user_id: int) -> dict[str, Any]:
        """Fetch a single user by ID.

        Args:
            user_id: The 7shifts user ID.

        Returns:
            User object.
        """
        return await self._request("GET", f"/users/{user_id}")

    # -------------------------------------------------------------------------
    # Shifts
    # -------------------------------------------------------------------------

    async def list_shifts(
        self,
        from_date: str | None = None,
        to_date: str | None = None,
        user_id: int | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        """List shifts, optionally filtered.

        Args:
            from_date: Start date filter (ISO 8601, e.g. "2026-01-01").
            to_date: End date filter (ISO 8601).
            user_id: Filter by assigned user ID.
            limit: Maximum number of shifts to return (default 50).

        Returns:
            Response containing a list of shift objects.
        """
        params: dict[str, Any] = {"limit": limit}
        if from_date is not None:
            params["from_date"] = from_date
        if to_date is not None:
            params["to_date"] = to_date
        if user_id is not None:
            params["user_id"] = user_id
        return await self._request("GET", "/shifts", params=params)

    async def create_shift(
        self,
        user_id: int,
        start: str,
        end: str,
        department_id: int | None = None,
        role_id: int | None = None,
    ) -> dict[str, Any]:
        """Create a new shift.

        Args:
            user_id: The user ID to assign the shift to.
            start: Shift start datetime (ISO 8601).
            end: Shift end datetime (ISO 8601).
            department_id: Optional department ID.
            role_id: Optional role ID.

        Returns:
            The created shift object.
        """
        payload: dict[str, Any] = {
            "user_id": user_id,
            "start": start,
            "end": end,
        }
        if department_id is not None:
            payload["department_id"] = department_id
        if role_id is not None:
            payload["role_id"] = role_id
        return await self._request("POST", "/shifts", json=payload)

    # -------------------------------------------------------------------------
    # Time Punches
    # -------------------------------------------------------------------------

    async def list_time_punches(
        self,
        from_date: str | None = None,
        to_date: str | None = None,
        user_id: int | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        """List time punches, optionally filtered.

        Args:
            from_date: Start date filter (ISO 8601).
            to_date: End date filter (ISO 8601).
            user_id: Filter by user ID.
            limit: Maximum number of punches to return (default 50).

        Returns:
            Response containing a list of time punch objects.
        """
        params: dict[str, Any] = {"limit": limit}
        if from_date is not None:
            params["from_date"] = from_date
        if to_date is not None:
            params["to_date"] = to_date
        if user_id is not None:
            params["user_id"] = user_id
        return await self._request("GET", "/time_punches", params=params)
