import pytest
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from backend.models import Tweet


@pytest.mark.asyncio
async def test_post_tweet(client, auth_headers, db_session, create_data):
    response = await client.post(
        "/api/tweets",
        headers=auth_headers,
        json={"tweet_data": "hello world", "tweet_media_ids": []},
    )

    assert response.status_code == 200
    response_data = response.json()
    assert response_data["result"] is True
    assert "tweet_id" in response_data


@pytest.mark.asyncio
async def test_post_tweet_with_missing_media(
    client, auth_headers, db_session, create_data
):
    response = await client.post(
        "/api/tweets",
        headers=auth_headers,
        json={"tweet_data": "hello world", "tweet_media_ids": [1]},
    )

    assert response.status_code == 404
    assert (
        response.json()["detail"]["error_message"]
        == "One or more media files not found"
    )


@pytest.mark.asyncio
async def test_post_tweet_unauthorized(client, auth_headers, db_session, create_data):
    headers = {"api-key": "password"}
    response = await client.post("/api/tweets", headers=headers)

    assert response.status_code == 401
    response_data = response.json()
    assert response_data["detail"]["result"] == False
    assert response_data["detail"]["error_message"] == "Invalid api key"


@pytest.mark.asyncio
async def test_delete_authored_tweet(client, auth_headers, db_session, create_data):
    response = await client.delete("/api/tweets/1", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == {"result": True}


@pytest.mark.asyncio
async def test_delete_non_authored_tweet(client, auth_headers, db_session, create_data):
    response = await client.delete("/api/tweets/2", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"]["error_message"] == "Tweet not found"


@pytest.mark.asyncio
async def test_delete_tweet_unauthorized(client, auth_headers, db_session, create_data):
    headers = {"api-key": "password"}
    response = await client.delete("/api/tweets/1", headers=headers)

    assert response.status_code == 401
    response_data = response.json()
    assert response_data["detail"]["result"] == False
    assert response_data["detail"]["error_message"] == "Invalid api key"


@pytest.mark.asyncio
async def test_like_tweet(client, auth_headers, db_session, create_data):
    response = await client.post("/api/tweets/2/likes", headers=auth_headers)

    assert response.status_code == 201
    assert response.json() == {"result": True}

    tweet_query = await db_session.execute(
        select(Tweet).where(Tweet.id == 2).options(selectinload(Tweet.likes))
    )
    tweet = tweet_query.scalar_one()
    assert any(user.id == 1 for user in tweet.likes)


@pytest.mark.asyncio
async def test_like_tweet_twice(client, auth_headers, db_session, create_data):
    response = await client.post("/api/tweets/1/likes", headers=auth_headers)

    assert response.status_code == 201
    assert response.json()["result"] == True

    tweet_query = await db_session.execute(
        select(Tweet).where(Tweet.id == 2).options(selectinload(Tweet.likes))
    )
    tweet = tweet_query.scalar_one()
    assert all(user.id != 1 for user in tweet.likes)


@pytest.mark.asyncio
async def test_like_tweet_unauthorized(client, auth_headers, db_session, create_data):
    headers = {"api-key": "password"}
    response = await client.post("/api/tweets/1/likes", headers=headers)

    assert response.status_code == 401
    response_data = response.json()
    assert response_data["detail"]["result"] == False
    assert response_data["detail"]["error_message"] == "Invalid api key"


@pytest.mark.asyncio
async def test_delete_like(client, auth_headers, db_session, create_data):
    response = await client.delete("/api/tweets/1/likes", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == {"result": True}

    tweet_query = await db_session.execute(
        select(Tweet).where(Tweet.id == 1).options(selectinload(Tweet.likes))
    )
    tweet = tweet_query.scalar_one()
    assert all(user.id != 1 for user in tweet.likes)


@pytest.mark.asyncio
async def test_delete_like_when_not_liked(
    client, auth_headers, db_session, create_data
):
    response = await client.delete("/api/tweets/2/likes", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"]["error_type"] == "Tweet not liked"


@pytest.mark.asyncio
async def test_delete_like_unauthorized(client, auth_headers, db_session, create_data):
    headers = {"api-key": "password"}
    response = await client.delete("/api/tweets/1/likes", headers=headers)

    assert response.status_code == 401
    response_data = response.json()
    assert response_data["detail"]["result"] == False
    assert response_data["detail"]["error_message"] == "Invalid api key"


@pytest.mark.asyncio
async def test_get_all_tweets_empty_feed(client, auth_headers, db_session, create_data):
    headers = {"api-key": "masha"}
    response = await client.get("/api/tweets", headers=headers)

    assert response.status_code == 200
    assert response.json() == {"result": True, "tweets": []}


@pytest.mark.asyncio
async def test_get_all_tweets_with_proper_order(
    client, auth_headers, db_session, create_data
):
    response = await client.get("/api/tweets", headers=auth_headers)

    assert response.status_code == 200
    response_data = response.json()
    assert response_data["result"] is True

    # check total tweets amount, order of tweet_id and corresponding likes amount
    assert len(response_data["tweets"]) == 3

    assert response_data["tweets"][0]["id"] == 4
    assert len(response_data["tweets"][0]["likes"]) == 2

    assert response_data["tweets"][1]["id"] == 3
    assert len(response_data["tweets"][1]["likes"]) == 1

    assert response_data["tweets"][2]["id"] == 2
    assert len(response_data["tweets"][2]["likes"]) == 0


@pytest.mark.asyncio
async def test_get_all_tweets_unauthorized(
    client, auth_headers, db_session, create_data
):
    headers = {"api-key": "password"}
    response = await client.get("/api/tweets", headers=headers)

    assert response.status_code == 401
    response_data = response.json()
    assert response_data["detail"]["result"] == False
    assert response_data["detail"]["error_message"] == "Invalid api key"
