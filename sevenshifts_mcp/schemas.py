"""Pydantic schemas for 7shifts MCP server."""

from typing import Annotated, Optional

from pydantic import BaseModel, Field


class ListUsersInput(BaseModel):
    """Input schema for list_users tool."""

    model_config = {"extra": "forbid"}

    limit: Annotated[int, Field(ge=1, le=1000, description="Maximum number of users to return")] = 50


class GetUserInput(BaseModel):
    """Input schema for get_user tool."""

    model_config = {"extra": "forbid"}

    user_id: Annotated[int, Field(gt=0, description="The ID of the user to retrieve")]


class ListShiftsInput(BaseModel):
    """Input schema for list_shifts tool."""

    model_config = {"extra": "forbid"}

    from_date: Annotated[Optional[str], Field(description="Start date in ISO format (YYYY-MM-DD)")] = None
    to_date: Annotated[Optional[str], Field(description="End date in ISO format (YYYY-MM-DD)")] = None
    user_id: Annotated[Optional[int], Field(gt=0, description="Filter shifts by user ID")] = None
    limit: Annotated[int, Field(ge=1, le=1000, description="Maximum number of shifts to return")] = 50


class CreateShiftInput(BaseModel):
    """Input schema for create_shift tool."""

    model_config = {"extra": "forbid"}

    user_id: Annotated[int, Field(gt=0, description="The user ID to assign the shift to")]
    start: Annotated[str, Field(description="Shift start time in ISO 8601 format")]
    end: Annotated[str, Field(description="Shift end time in ISO 8601 format")]
    department_id: Annotated[Optional[int], Field(gt=0, description="Department ID for the shift")] = None
    role_id: Annotated[Optional[int], Field(gt=0, description="Role ID for the shift")] = None


class ListTimePunchesInput(BaseModel):
    """Input schema for list_time_punches tool."""

    model_config = {"extra": "forbid"}

    from_date: Annotated[Optional[str], Field(description="Start date in ISO format (YYYY-MM-DD)")] = None
    to_date: Annotated[Optional[str], Field(description="End date in ISO format (YYYY-MM-DD)")] = None
    user_id: Annotated[Optional[int], Field(gt=0, description="Filter time punches by user ID")] = None
    limit: Annotated[int, Field(ge=1, le=1000, description="Maximum number of time punches to return")] = 50


class GetCompanyInput(BaseModel):
    """Input schema for get_company tool."""
    model_config = {"extra": "forbid"}


class ListLocationsInput(BaseModel):
    """Input schema for list_locations tool."""
    model_config = {"extra": "forbid"}


class ListDepartmentsInput(BaseModel):
    """Input schema for list_departments tool."""
    model_config = {"extra": "forbid"}
