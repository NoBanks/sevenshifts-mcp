"""Smoke tests for sevenshifts-mcp."""

import os
from unittest.mock import patch

import pytest

from sevenshifts_mcp.schemas import (
    GetCompanyInput,
    ListLocationsInput,
    ListDepartmentsInput,
    ListUsersInput,
    GetUserInput,
    ListShiftsInput,
    CreateShiftInput,
    ListTimePunchesInput,
)
from sevenshifts_mcp.server import _check_write_enabled, list_tools
from sevenshifts_mcp.client import SevenShiftsClient, SevenShiftsAPIError


@pytest.fixture(autouse=True)
def clean_env():
    original = dict(os.environ)
    for key in list(os.environ.keys()):
        if key.startswith("SEVENSHIFTS_"):
            del os.environ[key]
    yield
    os.environ.clear()
    os.environ.update(original)


@pytest.mark.asyncio
async def test_list_tools_registers_eight_tools():
    tools = await list_tools()
    names = {t.name for t in tools}
    assert names == {"get_company", "list_locations", "list_departments", "list_users", "get_user", "list_shifts", "create_shift", "list_time_punches"}


@pytest.mark.asyncio
async def test_all_tools_have_descriptions():
    for t in await list_tools():
        assert t.description and len(t.description) > 20


def test_get_company_empty():
    assert GetCompanyInput() is not None


def test_list_locations_empty():
    assert ListLocationsInput() is not None


def test_list_departments_empty():
    assert ListDepartmentsInput() is not None


def test_list_users_default():
    assert ListUsersInput().limit == 50


def test_get_user_valid():
    inp = GetUserInput(user_id=42)
    assert inp.user_id == 42


def test_list_shifts_default():
    assert ListShiftsInput().limit == 50


def test_create_shift_valid():
    inp = CreateShiftInput(user_id=12, start="2026-06-01T10:00:00", end="2026-06-01T18:00:00")
    assert inp.user_id == 12


def test_list_time_punches_default():
    assert ListTimePunchesInput().limit == 50


def test_write_gate_disabled_default():
    enabled, err = _check_write_enabled()
    assert enabled is False
    assert err == "write_disabled"


def test_write_gate_enables_with_env():
    with patch.dict(os.environ, {"SEVENSHIFTS_ALLOW_WRITE": "true"}):
        enabled, err = _check_write_enabled()
        assert enabled is True


def test_client_with_api_key():
    client = SevenShiftsClient(api_key="test-key")
    assert client is not None


def test_sevenshifts_api_error_carries_status_code():
    err = SevenShiftsAPIError(status_code=403, message="forbidden")
    assert err.status_code == 403
    assert err.message == "forbidden"
