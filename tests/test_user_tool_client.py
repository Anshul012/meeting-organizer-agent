import asyncio
import unittest
from unittest.mock import patch

import httpx

from agents.meeting_tool_client import execute_get_users


class GetUsersToolClientTests(unittest.TestCase):
    def test_sends_authenticated_request_to_users_endpoint(self):
        def handler(request):
            self.assertEqual(str(request.url), "https://api.example.test/users")
            self.assertEqual(
                request.headers["cookie"],
                "access_token=test-token"
            )
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "count": 1,
                    "users": [{"name": "Sam", "email": "sam@example.com"}]
                }
            )

        async def make_request():
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler)
            ) as client:
                return await execute_get_users(client, "test-token")

        with patch(
            "agents.meeting_tool_client.API_BASE_URL",
            "https://api.example.test/"
        ):
            result = asyncio.run(make_request())

        self.assertEqual(result["count"], 1)
        self.assertEqual(result["users"][0]["email"], "sam@example.com")


if __name__ == "__main__":
    unittest.main()
