import io
import os

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from ..src.main import create_app, Base, load_demo_db


tweet_id = None


@pytest_asyncio.fixture(scope="session", autouse=True)
async def client():
    engine = create_async_engine("sqlite+aiosqlite:///test.db")
    async_session = async_sessionmaker(
        engine, expire_on_commit=False, class_=AsyncSession
    )

    session = async_session()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    app = create_app(engine=engine, session=session)
    await load_demo_db(db_session=session)

    yield TestClient(app)

    await session.close()
    await engine.dispose()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    os.remove("./test.db")


def test_create_tweet(client):
    headers = {"Api-key": "1"}
    data = {
        "content": "Test tweet by user=1",
        "medias_id": [1]
    }

    response = client.post("http://127.0.0.1:8000/api/tweets", json=data, headers=headers)

    global tweet_id
    tweet_id = response.json()["tweet_id"]
    assert response.status_code == 200
    assert response.json()["result"] == True


def test_load_medias(client):
    headers = {"Api-key": "1"}
    with open("./tests/test_file.png", "rb") as image_file:
        image_data = io.BytesIO(image_file.read())
        response = client.post(
            "http://127.0.0.1:8000/api/medias",
            files={"file": ("test_file.png", image_data, "image/png")},
            headers=headers)

    assert response.status_code == 200
    assert response.json()["result"] == True


def test_delete_tweet(client):
    headers = {"Api-key": "1"}
    response = client.delete(f"http://127.0.0.1:8000/api/tweets/{tweet_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["result"] == True


def test_create_like(client):
    headers = {"Api-key": "1"}

    response = client.post("http://127.0.0.1:8000/api/tweets/10/likes", headers=headers)
    assert response.status_code == 200
    assert response.json()["result"] == True


def test_delete_like(client):
    headers = {"Api-key": "1"}

    response = client.delete("http://127.0.0.1:8000/api/tweets/10/likes", headers=headers)
    assert response.status_code == 200
    assert response.json()["result"] == True


def test_create_follow(client):
    headers = {"Api-key": "1"}

    response = client.post("http://127.0.0.1:8000/api/users/2/follow", headers=headers)
    assert response.status_code == 200
    assert response.json()["result"] == True


def test_delete_follow(client):
    headers = {"Api-key": "1"}

    response = client.delete("http://127.0.0.1:8000/api/users/2/follow", headers=headers)
    assert response.status_code == 200
    assert response.json()["result"] == True


def test_get_tweets(client):
    headers = {"Api-key": "1"}

    response = client.get("http://127.0.0.1:8000/api/tweets", headers=headers)
    assert response.status_code == 200
    assert response.json()["result"] == True


def test_get_user_info(client):
    response = client.get("http://127.0.0.1:8000/api/users/1")
    assert response.status_code == 200
    assert response.json()["result"] == True


def test_get_myself_info(client):
    headers = {"Api-key": "1"}

    response = client.get("http://127.0.0.1:8000/api/users/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["result"] == True
