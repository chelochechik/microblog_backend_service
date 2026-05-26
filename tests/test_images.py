import pytest


@pytest.mark.asyncio
async def test_post_image_can_get_image(client, auth_headers, db_session, create_data):
    response = await client.post(
        "/api/medias",
        headers=auth_headers,
        files={"file": ("photo.png", b"abc", "image/png")},
    )

    assert response.status_code == 200
    response_data = response.json()
    assert response_data["result"] is True
    assert "media_id" in response_data


@pytest.mark.asyncio
async def test_post_image_cannot_get_non_image(
    client, auth_headers, db_session, create_data
):
    response = await client.post(
        "/api/medias",
        headers=auth_headers,
        files={"file": ("test.txt", b"abc", "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["detail"]["error_message"] == "File must be an image"


@pytest.mark.asyncio
async def test_post_image_unauthorized(client, auth_headers, db_session, create_data):
    headers = {"api-key": "password"}
    response = await client.post("/api/medias", headers=headers)

    assert response.status_code == 401
    response_data = response.json()
    assert response_data["detail"]["result"] == False
    assert response_data["detail"]["error_message"] == "Invalid api key"
