import asyncio
import io

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient

from ..src.main import app


tweet_id = 1


@pytest_asyncio.fixture(scope="module")
async def client():
    yield TestClient(app)


@pytest.mark.asyncio
async def test_create_tweet(client):
    headers = {"Api-key": "1"}
    data = {
        "content": "Test tweet by user=1",
        "medias_id": [3]
    }

    response = client.post("http://127.0.0.1:8000/api/tweets", json=data, headers=headers)
    print(response)
    global tweet_id
    tweet_id = response.json()["tweet_id"]
    assert response.status_code == 200
    assert response.json()["result"] == True


@pytest.mark.asyncio
async def test_load_medias(client):
    headers = {"Api-key": "1"}
    with open("./tests/test_file.png", "rb") as image_file:
        image_data = io.BytesIO(image_file.read())
        response = client.post(
            "http://127.0.0.1:8000/api/medias",
            files={"file": ("test_file.png", image_data, "image/png")},
            headers=headers)

    assert response.status_code == 200
    assert response.json()["result"] == True


@pytest.mark.asyncio
async def test_delete_tweet(client):
    headers = {"Api-key": "1"}
    response = client.delete(f"http://127.0.0.1:8000/api/tweets/{tweet_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["result"] == True
