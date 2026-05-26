import os
from contextlib import asynccontextmanager

import aiofiles
import uvicorn
from fastapi import Depends, FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import (
    get_db,
    initialize_db_with_data,
)
from backend.exceptions import (
    FileNotImage,
    NotFollowYourself,
    TweetNotFound,
    TweetNotLiked,
    UserAlreadyFollowed,
    UserNotFollowed,
    UserNotFound,
)
from backend.models import User
from backend.schemas import TweetIn, TweetListOut, TweetPosted, UserOut
from backend.services import (
    add_follower,
    add_image,
    add_like,
    add_tweet,
    delete_tweet_in_db,
    get_authored_tweet,
    get_current_user,
    get_following_ids,
    get_tweet_with_likes,
    get_tweets_from_following,
    get_user_by_id,
    get_user_with_followers,
    remove_follower,
    remove_like,
)

UPLOAD_DIR = "/app/media"  # storage directory for images
MEDIA_URL = "/media"
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    await initialize_db_with_data()  # DB creation/initialization
    yield


app = FastAPI(title="Microblog API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # allows requests from these addresses
    allow_credentials=True,  # allows sharing cookies and authorization headers
    allow_methods=["*"],  # allows all HTTP methods
    allow_headers=["*"],  # allows all HTTP headers
)


@app.post(
    "/api/tweets",
    response_model=TweetPosted,
    summary="Post new tweet",
    description="Validation and creation of new tweet in DB",
)
async def post_tweet(
    tweet: TweetIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Creates a new tweet in DB.

    Request body:
    - `tweet_data` (str): tweet text, 1–280 characters
    - `tweet_media_ids` (list[int] | null): list of image IDs attached to the tweet
      If any media ID does not exist, the operation is rejected.

    Behavior:
    - Checks that all `tweet_media_ids` exist in DB.
      If some media IDs are missing, returns 404

    Errors:
    - 400: invalid tweet data (fails Pydantic schema `TweetIn`)
    - 404: one or more media files not found by the given `tweet_media_ids`

    Return:
    - 201: `TweetPosted` with `result=True` and the `tweet_id` of the created tweet
    """
    new_tweet = await add_tweet(tweet=tweet, current_user=current_user, db=db)
    return {"result": True, "tweet_id": new_tweet.id}


@app.post(
    "/api/medias",
    summary="Upload file(s) from tweet",
    description="Uploading via a form",
)
async def post_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Uploads an image, saves the file on disk, and creates DB record.

    Parameters:
    - `file` (multipart/form-data): binary image file
      (MIME type must start with `image/`)

    Behavior:
    - file is saved under `UPLOAD_DIR/<user_id>/`
    - URL is generated as `/<user_id>/<filename>` and stored in the `Image` record

    Errors:
    - 400: the file is not an image (MIME type does not start with `image/`)

    Return:
    - 200: `ImageOut` with `id` and `url` of the uploaded image
    """
    # validate file type
    if not file.content_type.startswith("image/"):  # type: ignore
        raise FileNotImage()

    # create directory for user images
    user_dir = os.path.join(UPLOAD_DIR, str(current_user.id))
    os.makedirs(user_dir, exist_ok=True)

    # build path for the file
    file_path = os.path.join(user_dir, file.filename)  # type: ignore

    # save file on disk
    async with aiofiles.open(file_path, "wb") as out_file:
        while media_content := await file.read(1024 * 1024):  # читаем по 1MB
            await out_file.write(media_content)

    # create DB record
    url = f"{MEDIA_URL}/{str(current_user.id)}/{file.filename}"
    new_image = await add_image(url=url, db=db)
    return {"result": True, "media_id": new_image.id}


@app.delete(
    "/api/tweets/{tweet_id}",
    summary="Delete tweet",
    description="Validation and deletion of a tweet in DB",
)
async def delete_tweet(
    tweet_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Deletes a tweet if it belongs to the current user.

    URL parameters:
    - `tweet_id`: ID of the tweet to delete

    Behavior:
    - checks that the tweet exists and belongs to `current_user`.
    - if the tweet is not found or does not belong to the user, returns 404

    Errors:
    - 404: tweet not found or not belonging to the current user

    Return:
    - 200: `{"result": True}` on successful deletion
    """
    deleted_tweet = await get_authored_tweet(
        tweet_id=tweet_id, user=current_user, db=db
    )
    if not deleted_tweet:
        raise TweetNotFound()

    await delete_tweet_in_db(tweet=deleted_tweet, db=db)
    return {"result": True}


@app.post(
    "/api/tweets/{tweet_id}/likes", status_code=201, summary="Put 'like' on tweet"
)
async def like_tweet(
    tweet_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    The user likes a tweet. If the user has already liked it, returns 400.

    URL parameters:
    - `tweet_id`: ID of the tweet to like

    Errors:
    - 404: tweet with this `id` not found

    Return:
    - 201: `{"result": True}` on successful like
    - 200: `{"result": True, "action": "unliked"}` if the user has already liked this tweet
    """
    liked_tweet = await get_tweet_with_likes(tweet_id=tweet_id, db=db)
    if not liked_tweet:
        raise TweetNotFound()

    if current_user in liked_tweet.likes:
        await remove_like(tweet=liked_tweet, user=current_user, db=db)
        return {"result": True, "action": "unliked"}

    await add_like(tweet=liked_tweet, user=current_user, db=db)
    return {"result": True}


@app.delete(
    "/api/tweets/{tweet_id}/likes", status_code=200, summary="Delete like from tweet"
)
async def delete_like(
    tweet_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    The user removes their like from a tweet.

    URL parameters:
    - 'tweet_id': ID of the tweet to remove the like from

    Errors:
    - 404: tweet not found
    - 404: the tweet was not liked by the user (`Tweet not liked`)

    Return:
    - 200: `{"result": True}` on successful removal of like
    """
    unliked_tweet = await get_tweet_with_likes(tweet_id=tweet_id, db=db)
    if not unliked_tweet:
        raise TweetNotFound()

    if current_user in unliked_tweet.likes:
        await remove_like(tweet=unliked_tweet, user=current_user, db=db)
        return {"result": True}

    raise TweetNotLiked()


@app.post("/api/users/{user_id}/follow", summary="Follow user")
async def follow_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    The user follows another user.

    URL parameters:
    - `user_id`: ID of the user to follow

    Behavior:
    - it is not allowed to follow yourself
    - if the user is already followed, returns 400

    Errors:
    - 400: attempt to follow yourself or already subscribed
    - 404: target user not found

    Return:
    - 200: `{"result": True}` on successful subscription
    """
    if user_id == current_user.id:
        raise NotFollowYourself()

    followed_user = await get_user_with_followers(user_id=user_id, db=db)
    if not followed_user:
        raise UserNotFound()

    if current_user not in followed_user.followers:
        await add_follower(
            followed_user=followed_user, following_user=current_user, db=db
        )
        return {"result": True}

    raise UserAlreadyFollowed()


@app.delete("/api/users/{user_id}/follow", status_code=200, summary="Unfollow user")
async def unfollow_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    The user unfollows another user (removes themselves from their followers).

    URL parameters:
    - `user_id`: ID of the user to unfollow

    Errors:
    - 404: target user not found
    - 404: user don't follow the target user (`User not followed`).

    Return:
    - 200: `{"result": True}` on successful unfollow
    """

    unfollowed_user = await get_user_with_followers(user_id=user_id, db=db)
    if not unfollowed_user:
        raise UserNotFound()

    if current_user in unfollowed_user.followers:
        await remove_follower(
            unfollowed_user=unfollowed_user, unfollowing_user=current_user, db=db
        )
        return {"result": True}

    raise UserNotFollowed()


@app.get(
    "/api/tweets",
    response_model=TweetListOut,
    status_code=200,
    summary="Get list of tweets from followers",
    description="Returns list of tweets from users followed by current user, sorted by likes count descending",
)
async def get_all_tweets(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Returns a list of tweets from users the current user follows.

    Behavior:
    - first retrieves `id`s of users followed by `current_user`
    - then loads tweets from these users
    - sorting by popularity: tweets with the most likes come first

    Errors:
    - No 404 when there are no tweets; an empty list is returned

    Return:
    - 200: `TweetListOut` with `result=True` and the `tweets` list
    """
    following_ids = await get_following_ids(user=current_user, db=db)
    if not following_ids:
        return {"result": True, "tweets": []}

    sorted_tweets = await get_tweets_from_following(following_ids=following_ids, db=db)

    return {
        "result": True,
        "tweets": [
            {
                "id": tweet.id,
                "content": tweet.content,
                "attachments": [image.url for image in tweet.attachments],
                "author": tweet.author,
                "likes": tweet.likes,
            }
            for tweet in sorted_tweets
        ],
    }


@app.get(
    "/api/users/me",
    response_model=UserOut,
    status_code=200,
    summary="Get info about current user",
)
async def get_info_about_current_user(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Returns detailed information about the current user.

    Parameters:
    - `api-key` in header (via `get_current_user` dependency)

    Return:
    - 200: `UserOut` with `result=True` and the `user` object
      (including `followers` and `following`)
    """
    return {"result": True, "user": current_user}


@app.get(
    "/api/users/{user_id}",
    response_model=UserOut,
    status_code=200,
    summary="Get info about user by id",
)
async def get_info_about_some_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Returns detailed information about a user by their ID.

    URL parameters:
    - `user_id`: ID of the user to get info about

    Errors:
    - 404: user with this `id` not found

    Return:
    - 200: `UserOut` with `result=True` and the `user` object
      (including `followers` and `following`)
    """
    user = await get_user_by_id(user_id=user_id, db=db)
    if not user:
        raise UserNotFound()

    return {"result": True, "user": user}


if __name__ == "__main__":
    uvicorn.run("backend.app:app", host="0.0.0.0", port=8000, reload=False)
