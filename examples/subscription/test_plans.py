"""A synthetic consumer suite. Run in the reviewed adapter container only."""

import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from flask import Flask


@pytest.fixture
def client():
    mode = os.environ["PLAN_BACKEND"]
    if mode == "legacy":
        app = Flask(__name__)

        @app.get("/plans/<plan>")
        def old_plan(plan):
            return {"plan": plan, "limits": {"seats": 5 if plan == "team" else 1}}

        with app.test_client() as legacy:
            yield legacy
    else:
        api = FastAPI()

        @api.get("/plans/{plan}")
        def new_plan(plan: str):
            team_seats = 3 if mode == "regression" else 5
            return {
                "limits": {"seats": team_seats if plan == "team" else 1},
                "plan": plan,
            }

        with TestClient(api) as candidate:
            yield candidate


@pytest.mark.parametrize("plan", ["solo", "team"])
def test_plan(client, plan, reposhift):
    response = client.get(f"/plans/{plan}")
    assert response.status_code == 200
    reposhift(plan, response)
