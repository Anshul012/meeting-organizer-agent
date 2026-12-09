import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.user import router
from dependencies.auth import get_current_user


class UserApiTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()

    def test_requires_authentication(self):
        response = self.client.get("/users")

        self.assertEqual(response.status_code, 401)

    def test_returns_directory_to_authenticated_user(self):
        self.app.dependency_overrides[get_current_user] = (
            lambda: {"Idpk": 1}
        )
        with patch(
            "api.user.get_users",
            return_value=[
                {"name": "Sam", "email": "sam@example.com"}
            ]
        ):
            response = self.client.get("/users")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(
            response.json()["users"][0]["email"],
            "sam@example.com"
        )


if __name__ == "__main__":
    unittest.main()
