"""7shifts MCP Server."""

import asyncio
import json
import os
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .client import SevenShiftsClient, SevenShiftsAPIError
from .schemas import (
    GetCompanyInput,
    ListLocationsInput,
    ListDepartmentsInput,
    ListUsersInput,
    GetUserInput,
    ListShiftsInput,
    CreateShiftInput,
    ListTimePunchesInput,
)


APP_NAME = "sevenshifts-mcp"
server = Server(APP_NAME)


def _check_write_enabled() -> tuple[bool, str | None]:
    enabled = os.environ.get("SEVENSHIFTS_ALLOW_WRITE", "false")
    if enabled.lower() != "true":
        return False, "write_disabled"
    return True, None


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(name="get_company", description="Read the operator's 7shifts company metadata.", inputSchema={"type": "object", "properties": {}, "required": []}),
        Tool(name="list_locations", description="Inventory restaurant locations on the operator's 7shifts account.", inputSchema={"type": "object", "properties": {}, "required": []}),
        Tool(name="list_departments", description="Inventory departments (kitchen, FOH, bar, etc.) on the operator's account.", inputSchema={"type": "object", "properties": {}, "required": []}),
        Tool(name="list_users", description="List team members on the operator's 7shifts account.", inputSchema={"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 500}}, "required": []}),
        Tool(name="get_user", description="Get full metadata for a single team member by id.", inputSchema={"type": "object", "properties": {"user_id": {"type": "integer", "minimum": 1}}, "required": ["user_id"]}),
        Tool(name="list_shifts", description="List shifts with optional date + user filter.", inputSchema={"type": "object", "properties": {"from_date": {"type": "string"}, "to_date": {"type": "string"}, "user_id": {"type": "integer"}, "limit": {"type": "integer", "minimum": 1, "maximum": 500}}, "required": []}),
        Tool(name="create_shift", description="Create a new shift on the operator's 7shifts account. Gated by SEVENSHIFTS_ALLOW_WRITE=true because shifts immediately appear on a real team member's schedule.", inputSchema={"type": "object", "properties": {"user_id": {"type": "integer", "minimum": 1}, "start": {"type": "string"}, "end": {"type": "string"}, "department_id": {"type": "integer"}, "role_id": {"type": "integer"}}, "required": ["user_id", "start", "end"]}),
        Tool(name="list_time_punches", description="List time-punch records with optional date + user filter. Used by payroll-ops agents.", inputSchema={"type": "object", "properties": {"from_date": {"type": "string"}, "to_date": {"type": "string"}, "user_id": {"type": "integer"}, "limit": {"type": "integer", "minimum": 1, "maximum": 500}}, "required": []}),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    client = SevenShiftsClient()
    try:
        if name == "get_company":
            _ = GetCompanyInput(**arguments)
            result = await client.get_company()
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "list_locations":
            _ = ListLocationsInput(**arguments)
            result = await client.list_locations()
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "list_departments":
            _ = ListDepartmentsInput(**arguments)
            result = await client.list_departments()
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "list_users":
            validated = ListUsersInput(**arguments)
            result = await client.list_users(limit=validated.limit)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "get_user":
            validated = GetUserInput(**arguments)
            result = await client.get_user(user_id=validated.user_id)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "list_shifts":
            validated = ListShiftsInput(**arguments)
            result = await client.list_shifts(
                from_date=validated.from_date,
                to_date=validated.to_date,
                user_id=validated.user_id,
                limit=validated.limit,
            )
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "create_shift":
            enabled, error = _check_write_enabled()
            if not enabled:
                return [TextContent(type="text", text=json.dumps({"error": error, "message": "SEVENSHIFTS_ALLOW_WRITE must be set to 'true' to enable shift creation."}))]
            validated = CreateShiftInput(**arguments)
            result = await client.create_shift(
                user_id=validated.user_id,
                start=validated.start,
                end=validated.end,
                department_id=validated.department_id,
                role_id=validated.role_id,
            )
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "list_time_punches":
            validated = ListTimePunchesInput(**arguments)
            result = await client.list_time_punches(
                from_date=validated.from_date,
                to_date=validated.to_date,
                user_id=validated.user_id,
                limit=validated.limit,
            )
            return [TextContent(type="text", text=json.dumps(result))]

        else:
            return [TextContent(type="text", text=json.dumps({"error": "unknown_tool", "name": name}))]

    except SevenShiftsAPIError as e:
        return [TextContent(type="text", text=json.dumps({"error": "sevenshifts_api_error", "status_code": e.status_code, "message": e.message}))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": "internal_error", "message": str(e)}))]
    finally:
        await client.close()


async def main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def main_sync() -> None:
    asyncio.run(main())


if __name__ == "__main__":
    main_sync()
