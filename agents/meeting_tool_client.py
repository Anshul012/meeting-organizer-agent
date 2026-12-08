import httpx

from core.config import API_BASE_URL


def _meeting_url(path):
    if not API_BASE_URL:
        raise RuntimeError("API_BASE_URL is not configured")
    return f"{API_BASE_URL.rstrip('/')}/meetings{path}"


def _error_result(response):
    try:
        details = response.json()
    except ValueError:
        details = response.text

    return {
        "success": False,
        "status_code": response.status_code,
        "error": details
    }


async def execute_create_meeting(client, meeting_data, access_token):
    response = await client.post(
        _meeting_url(""),
        json=meeting_data,
        headers={
            "Cookie": f"access_token={access_token}",
            "Content-Type": "application/json"
        }
    )

    if response.is_error:
        return _error_result(response)
    return response.json()


async def execute_get_meetings(client, meeting_filters, access_token):
    params = {
        key: meeting_filters[key]
        for key in ("start_date", "end_date")
        if meeting_filters.get(key)
    }

    response = await client.get(
        _meeting_url(""),
        params=params,
        headers={"Cookie": f"access_token={access_token}"}
    )

    if response.is_error:
        return _error_result(response)
    return response.json()


async def execute_delete_meeting(client, meeting_id, access_token):
    response = await client.delete(
        _meeting_url(f"/{meeting_id}"),
        headers={"Cookie": f"access_token={access_token}"}
    )

    if response.is_error:
        try:
            result = response.json()
        except ValueError:
            result = {}

        return {
            "success": False,
            "status_code": response.status_code,
            "message": result.get(
                "detail",
                "Unable to delete the meeting."
            )
        }

    try:
        return response.json()
    except ValueError:
        return {
            "success": False,
            "message": response.text
        }
