import pytest
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from backend.models import User


@pytest.mark.asyncio
async def test_get_info_about_current_user(
    client, auth_headers, db_session, create_data
):
    response = await client.get("/api/users/me", headers=auth_headers)

    assert response.status_code == 200
    response_data = response.json()
    assert response_data["result"] is True
    assert response_data["user"]["id"] == 1
    assert response_data["user"]["name"] == "Vasya"


@pytest.mark.asyncio
async def test_get_info_about_current_user_unauthorized(
    client, auth_headers, db_session, create_data
):
    headers = {"api-key": "password"}
    response = await client.get("/api/users/me", headers=headers)

    assert response.status_code == 401
    response_data = response.json()
    assert response_data["detail"]["result"] == False
    assert response_data["detail"]["error_message"] == "Invalid api key"


@pytest.mark.asyncio
async def test_get_info_about_some_user(client, auth_headers, db_session, create_data):
    response = await client.get("/api/users/2", headers=auth_headers)

    assert response.status_code == 200
    response_data = response.json()
    assert response_data["result"] is True
    assert response_data["user"]["id"] == 2
    assert response_data["user"]["name"] == "Petya"


@pytest.mark.asyncio
async def test_get_info_about_some_user_not_found(
    client, auth_headers, db_session, create_data
):
    response = await client.get("/api/users/999", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"]["error_message"] == "User not found"


@pytest.mark.asyncio
async def test_get_info_about_some_user_unauthorized(
    client, auth_headers, db_session, create_data
):
    headers = {"api-key": "password"}
    response = await client.get("/api/users/1", headers=headers)

    assert response.status_code == 401
    response_data = response.json()
    assert response_data["detail"]["result"] == False
    assert response_data["detail"]["error_message"] == "Invalid api key"


@pytest.mark.asyncio
async def test_follow_valid_user(client, auth_headers, db_session, create_data):
    response = await client.post("/api/users/4/follow", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == {"result": True}

    who_follows_query = await db_session.execute(
        select(User).where(User.id == 1).options(selectinload(User.following))
    )
    who_follows = who_follows_query.scalar_one()

    who_followed_query = await db_session.execute(
        select(User).where(User.id == 4).options(selectinload(User.followers))
    )
    who_followed = who_followed_query.scalar_one()

    assert any(user.id == 1 for user in who_followed.followers)
    assert any(user.id == 4 for user in who_follows.following)


@pytest.mark.asyncio
async def test_follow_invalid_user(client, auth_headers, db_session, create_data):
    response = await client.post("/api/users/999/follow", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"]["error_type"] == "Not found"


@pytest.mark.asyncio
async def test_follow_self(client, auth_headers, db_session, create_data):
    response = await client.post("/api/users/1/follow", headers=auth_headers)

    assert response.status_code == 400
    assert response.json()["detail"]["error_message"] == "You cannot follow yourself"


@pytest.mark.asyncio
async def test_follow_user_unauthorized(client, auth_headers, db_session, create_data):
    headers = {"api-key": "password"}
    response = await client.post("/api/users/1/follow", headers=headers)

    assert response.status_code == 401
    response_data = response.json()
    assert response_data["detail"]["result"] == False
    assert response_data["detail"]["error_message"] == "Invalid api key"


@pytest.mark.asyncio
async def test_unfollow_user(client, auth_headers, db_session, create_data):
    response = await client.delete("/api/users/2/follow", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == {"result": True}

    who_unfollows_query = await db_session.execute(
        select(User).where(User.id == 1).options(selectinload(User.following))
    )
    who_unfollows = who_unfollows_query.scalar_one()

    who_unfollowed_query = await db_session.execute(
        select(User).where(User.id == 2).options(selectinload(User.followers))
    )
    who_unfollowed = who_unfollowed_query.scalar_one()

    assert all(user.id != 1 for user in who_unfollowed.followers)
    assert all(user.id != 2 for user in who_unfollows.following)


@pytest.mark.asyncio
async def test_unfollow_user_when_not_following(
    client, auth_headers, db_session, create_data
):
    response = await client.delete("/api/users/4/follow", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"]["error_type"] == "User not followed"


@pytest.mark.asyncio
async def test_unfollow_user_unauthorized(
    client, auth_headers, db_session, create_data
):
    headers = {"api-key": "password"}
    response = await client.delete("/api/users/1/follow", headers=headers)

    assert response.status_code == 401
    response_data = response.json()
    assert response_data["detail"]["result"] == False
    assert response_data["detail"]["error_message"] == "Invalid api key"
