# Teamup Workflow Worker

A Mistral Workflow worker that manages events on a Teamup shared calendar
through the Teamup API. Deployed as a managed Mistral deployment; the worker
authenticates with the service-account token Mistral injects.

## Secrets

Two workspace secrets must exist and be bound to the deployment:

- `TEAMUP_API_KEY`: your Teamup API key
- `TEAMUP_CALENDAR_KEY`: the calendar key from the modify-level share link

Never store these values in this repository.

## Workflow: teamup-manage

Single entrypoint taking a JSON input with an `action` field:

- `create_event`: `subcalendar_id`, `title`, `all_day`, `start_dt`, `end_dt`,
  optional `notes`, `location`. Timed events use ISO 8601 with UTC offset
  (e.g. `2026-06-13T19:00:00+02:00`); all-day events use `YYYY-MM-DD`.
- `update_event`: same fields plus `event_id`.
- `delete_event`: `event_id`.
- `list_events`: `start_date`, `end_date` (`YYYY-MM-DD`), optional `tz`.
- `get_subcalendars`: no parameters; returns the calendar configuration
  including sub-calendar IDs.

Example execution:

    curl -X POST https://api.mistral.ai/v1/workflows/teamup-manage/execute \
      -H "Authorization: Bearer $MISTRAL_API_KEY" \
      -H "Content-Type: application/json" \
      -d '{"input": {"action": "create_event", "subcalendar_id": 123456,
            "title": "Dinner with the in-laws", "all_day": false,
            "start_dt": "2026-06-13T19:00:00+02:00",
            "end_dt": "2026-06-13T22:00:00+02:00"}}'
