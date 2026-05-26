from typing import List

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.database import get_db
from backend.exceptions import InvalidAPIKey, MissingFiles
from backend.models import Image, Tweet, User, followers_table
from backend.schemas import TweetIn


async def get_current_user(
    api_key: str = Header(alias="api-key"),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Checks the API‑key and returns the current user.
    If the key is invalid or the user is not found, returns 401.

    Params:
    - `api-key` (header): string with the user's API‑key

    Errors:
    - 401: invalid `api-key` (invalid or non-existent user)
    """
    query = (
        select(User)
        .where(User.api_key == api_key)
        .options(selectinload(User.following), selectinload(User.followers))
    )

    user_result = await db.execute(query)
    user = user_result.scalar_one_or_none()

    if not user:
        raise InvalidAPIKey()
    return user


async def add_tweet(tweet: TweetIn, current_user: User, db: AsyncSession):
    """
    Create a new tweet and attach media files.

    Creates a tweet record in the database for the current user. If media IDs
    are provided, validates that all images exist and attaches them to the tweet.

    Args:
        tweet: Tweet input data containing tweet_text and optional tweet_media_ids
        current_user: The authenticated user who will post the tweet
        db: Async SQLAlchemy database session

    Returns:
        Tweet: The newly created tweet object with ID.

    Raises:
        MissingFiles: HTTP 404 if one or more media IDs don't exist in the database
    """
    # create the tweet record in DB
    new_tweet = Tweet(content=tweet.tweet_data, author_id=current_user.id)

    db.add(new_tweet)
    await db.flush()

    # attach images, if provided
    if tweet.tweet_media_ids:
        images_result = await db.execute(
            select(Image).where(Image.id.in_(tweet.tweet_media_ids))
        )
        images = images_result.scalars().all()

        # check that all image IDs exist in DB
        if len(images) != len(tweet.tweet_media_ids):
            raise MissingFiles()

        for image in images:
            image.tweet = new_tweet

    await db.commit()
    await db.refresh(new_tweet)
    return new_tweet


async def add_image(url: str, db: AsyncSession) -> Image:
    """
    Create a new image record in the database.

    Args:
        url: The URL path where the image is accessible
        db: Async SQLAlchemy database session

    Returns:
        new_image: The newly created image object with ID and URL
    """
    new_image = Image(url=url)

    db.add(new_image)
    await db.commit()
    await db.refresh(new_image)
    return new_image


async def get_authored_tweet(
    tweet_id: int, user: User, db: AsyncSession
) -> Tweet | None:
    """
    Retrieve a tweet by ID if it belongs to the specified user.

    Args:
        tweet_id: The ID of the tweet to retrieve
        user: The user who should own the tweet
        db: Async SQLAlchemy database session

    Returns:
        Tweet | None: The tweet if found and owned by the user, otherwise None.
    """
    query = select(Tweet).where(Tweet.id == tweet_id, Tweet.author_id == user.id)
    tweet_result = await db.execute(query)
    tweet = tweet_result.scalar_one_or_none()
    return tweet


async def delete_tweet_in_db(tweet: Tweet, db: AsyncSession):
    """
    Delete a tweet from the database.

    Args:
        tweet: The tweet object to delete
        db: Async SQLAlchemy database session
    """
    await db.delete(tweet)
    await db.commit()


async def get_tweet_with_likes(tweet_id: int, db: AsyncSession):
    """
    Retrieve a tweet by ID with eagerly loaded likes relationship.

    Args:
        tweet_id: The ID of the tweet to retrieve
        db: Async SQLAlchemy database session

    Returns:
        Tweet | None: The tweet with loaded likes, or None if not found
    """
    query = select(Tweet).where(Tweet.id == tweet_id).options(selectinload(Tweet.likes))
    tweet_result = await db.execute(query)
    tweet = tweet_result.scalar_one_or_none()
    return tweet


async def add_like(tweet: Tweet, user: User, db: AsyncSession):
    """
    Add a like to a tweet from a user.

    Appends the user to the tweet's likes relationship and commits the change.

    Args:
        tweet: The tweet to like.
        user: The user who is liking the tweet.
        db: Async SQLAlchemy database session.
    """
    tweet.likes.append(user)
    await db.commit()


async def remove_like(tweet: Tweet, user: User, db: AsyncSession):
    """
    Remove a like from a tweet by a user.

    Removes the user from the tweet's likes relationship and commits the change.

    Args:
        tweet: The tweet to unlike
        user: The user who is removing their like
        db: Async SQLAlchemy database session
    """
    tweet.likes.remove(user)
    await db.commit()


async def get_user_with_followers(user_id: int, db: AsyncSession) -> User | None:
    """
    Retrieve a user by ID with eagerly loaded followers relationship.

    Args:
        user_id: The ID of the user to retrieve
        db: Async SQLAlchemy database session

    Returns:
        User | None: The user with loaded followers, or None if not found
    """
    query = select(User).where(User.id == user_id).options(selectinload(User.followers))
    user_result = await db.execute(query)
    user = user_result.scalar_one_or_none()
    return user


async def add_follower(followed_user: User, following_user: User, db: AsyncSession):
    """
    Add a follower relationship (user follows another user).
    Appends the following_user to the followed_user's followers relationship.

    Args:
        followed_user: The user being followed
        following_user: The user who is following
        db: Async SQLAlchemy database session
    """
    followed_user.followers.append(following_user)
    await db.commit()


async def remove_follower(
    unfollowed_user: User, unfollowing_user: User, db: AsyncSession
):
    """
    Remove a follower relationship (user unfollows another user).
    Removes the unfollowing_user from the unfollowed_user's followers relationship
    and refreshes the unfollowed_user object.

    Args:
        unfollowed_user: The user being unfollowed
        unfollowing_user: The user who is unfollowing
        db: Async SQLAlchemy database session
    """
    unfollowed_user.followers.remove(unfollowing_user)
    await db.commit()
    await db.refresh(unfollowed_user)


async def get_following_ids(user: User, db: AsyncSession):
    """
    Retrieve the IDs of users that the given user is following.

    Args:
        user: The user whose following list to retrieve
        db: Async SQLAlchemy database session

    Returns:
        following_ids: List of user IDs that the given user is following
    """
    following_ids_query = (
        select(User.id)
        .join(
            followers_table,
            User.id == followers_table.c.following_id,
        )
        .where(followers_table.c.follower_id == user.id)
    )
    user_ids_result = await db.execute(following_ids_query)
    following_ids = user_ids_result.scalars().all()
    return following_ids


async def get_tweets_from_following(following_ids: List[int], db: AsyncSession):
    """
    Retrieve tweets from users that the current user follows, sorted by likes.
    Fetches all tweets from the specified user IDs, eagerly loads author,
    attachments, and likes relationships, then sorts by like count descending.

    Args:
        following_ids: List of user IDs to fetch tweets from
        db: Async SQLAlchemy database session

    Returns:
        sorted_tweets: Tweets sorted by likes count (descending), with loaded
            author, attachments, and likes relationships
    """
    tweets_query = (
        select(Tweet)
        .options(
            selectinload(Tweet.author),
            selectinload(Tweet.attachments),
            selectinload(Tweet.likes),
        )
        .where(Tweet.author_id.in_(following_ids))
    )

    tweets_result = await db.execute(tweets_query)
    tweets = tweets_result.scalars().all()
    sorted_tweets = sorted(tweets, key=lambda tweet: len(tweet.likes), reverse=True)

    return sorted_tweets


async def get_user_by_id(user_id: int, db: AsyncSession) -> User | None:
    """
    Retrieve a user by ID with eagerly loaded followers and following relationships.

    Args:
        user_id: The ID of the user to retrieve
        db: Async SQLAlchemy database session

    Returns:
        User | None: The user with loaded followers and following, or None if not found
    """
    query = (
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.followers), selectinload(User.following))
    )
    user_result = await db.execute(query)
    user = user_result.scalar_one_or_none()
    return user
