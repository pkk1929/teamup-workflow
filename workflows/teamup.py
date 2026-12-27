"""Teamup Calendar workflow.

A single workflow, `teamup-manage`, that creates, updates, lists and deletes
events on a Teamup calendar through the Teamup API, using the
TEAMUP_API_KEY and TEAMUP_CALENDAR_KEY environment variables bound as
workspace secrets on the deployment.

Timezone conventions (Teamup API):
- all_day events: start_dt / end_dt / start_date / end_date use "YYYY-MM-DD"
- timed events: start_dt / end_dt use ISO 8601 with UTC offset,
  e.g. "2026-06-13T19:00:00+02:00"

Note: httpx and os are imported inside the activity, not at module level,
because the workflow sandbox restricts imports in workflow definitions.
"""
from typing import Any, Literal, Optional

import mistralai.workflows as workflows
from pydantic import BaseModel

TEAMUP_BASE = "https://api.teamup.com"
DEFAULT_TZ = "Europe/London"


class TeamupInput(BaseModel):
    action: Literal[
        "create_event",
        "update_event",
        "delete_event",
        "list_events",
        "get_subcalendars",
    ]
    # Target calendar is fixed by the TEAMUP_CALENDAR_KEY secret.
    subcalendar_id: Optional[int] = None
    title: Optional[str] = None
    all_day: bool = False
    start_dt: Optional[str] = None
    end_dt: Optional[str] = None
    notes: Optional[str] = None
    location: Optional[str] = None
    event_id: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    tz: str = DEFAULT_TZ


def _require_env(name: str) -> str:
    import os

    value = os.environ.get(name)
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def _build_payload(i: TeamupInput) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    if i.subcalendar_id is not None:
        payload["subcalendar_id"] = i.subcalendar_id
    if i.title is not None:
        payload["title"] = i.title
    if i.all_day:
        payload["all_day"] = True
    if i.start_dt is not None:
        payload["start_dt"] = i.start_dt
    if i.end_dt is not None:
        payload["end_dt"] = i.end_dt
    if i.notes is not None:
        payload["notes"] = i.notes
    if i.location is not None:
        payload["location"] = i.location
    return payload


@workflows.activity()
async def call_teamup(
    method: str,
    path: str,
    params: Optional[dict[str, Any]] = None,
    json_body: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    import httpx

    api_key = _require_env("TEAMUP_API_KEY")
    calendar_key = _require_env("TEAMUP_CALENDAR_KEY")
    url = f"{TEAMUP_BASE}/{calendar_key}{path}"
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.request(
            method,
            url,
            params=params,
            json=json_body,
            headers={"Teamup-Token": api_key},
        )
        if resp.status_code not in (200, 201, 204):
            return {
                "ok": False,
                "status": resp.status_code,
                "error": resp.text[:2000],
            }
        if resp.status_code == 204:
            return {"ok": True, "deleted": True}
        return {"ok": True, "data": resp.json()}


@workflows.workflow.define(name="teamup-manage")
class TeamupManage:
    @workflows.workflow.entrypoint
    async def run(self, input: TeamupInput) -> dict[str, Any]:
        if input.action == "create_event":
            return await call_teamup("POST", "/events", json_body=_build_payload(input))

        if input.action == "update_event":
            if not input.event_id:
                raise ValueError("event_id is required for update_event")
            return await call_teamup(
                "PATCH", f"/events/{input.event_id}", json_body=_build_payload(input)
            )

        if input.action == "delete_event":
            if not input.event_id:
                raise ValueError("event_id is required for delete_event")
            return await call_teamup("DELETE", f"/events/{input.event_id}")

        if input.action == "list_events":
            if not (input.start_date and input.end_date):
                raise ValueError("start_date and end_date (YYYY-MM-DD) are required for list_events")
            return await call_teamup(
                "GET",
                "/events",
                params={
                    "startDate": input.start_date,
                    "endDate": input.end_date,
                    "tz": input.tz,
                },
            )

        if input.action == "get_subcalendars":
            return await call_teamup("GET", "/configuration")

        raise ValueError(f"Unknown action: {input.action}")
