from typing import List, Optional

from pydantic import BaseModel, Field


class TweetIn(BaseModel):
    """
    Input schema for creating a new tweet.

    Fields:
    - `tweet_data`: text of the tweet (1–280 characters)
    - `tweet_media_ids`: optional list of image IDs to attach to the tweet
    """

    tweet_data: str = Field(..., min_length=1, max_length=280)
    tweet_media_ids: Optional[List[int]] = Field(default=None)


class TweetPosted(BaseModel):
    """
    Response schema for a successfully created tweet.

    Fields:
    - `result`: always `True` if the tweet was created
    - `tweet_id`: ID of the created tweet (useful for client)
    """

    result: bool = True
    tweet_id: int


class TweetOut(BaseModel):
    """
    Schema for a single tweet in API responses (with author and likes).

    Fields:
    - `id`: tweet ID
    - `content`: text of the tweet
    - `attachments`: list of URLs for attached images
    - `author`: user who wrote the tweet (`UserListIn`)
    - `likes`: list of users who liked this tweet (`UserListIn`)
    """

    id: int
    content: str
    attachments: List[str]
    author: "UserListIn"
    likes: List["UserListIn"]

    class Config:
        from_attributes = True


class TweetListOut(BaseModel):
    """
    Schema for list of tweets from followers.

    Fields:
    - `result`: always `True` if the request succeeded
    - `tweets`: list of `TweetOut` objects
    """

    result: bool = True
    tweets: List[TweetOut]


class ImageOut(BaseModel):
    """
    Schema for uploaded image metadata.

    Fields:
    - `id`: image ID
    - `url`: path/URL to access the image
    """

    id: int
    url: str

    class Config:
        from_attributes = True


class UserListIn(BaseModel):
    """
    Minimal schema for a user (ID and name), used inside `TweetOut` and `UserProfile`.

    Fields:
    - `id`: user ID
    - `name`: username
    """

    id: int
    name: str

    class Config:
        from_attributes = True


class UserProfile(BaseModel):
    """
    Full profile information about a user.

    Fields:
    - `id`: user ID
    - `name`: username
    - `followers`: list of users who follow this user
    - `following`: list of users this user is following
    """

    id: int
    name: str
    followers: List[UserListIn]
    following: List[UserListIn]

    class Config:
        from_attributes = True


class UserOut(BaseModel):
    """
    Wrapper schema for user info responses.

    Fields:
    - `result`: always `True` if the request succeeded
    - `user`: `UserProfile` object
    """

    result: bool = True
    user: UserProfile


class ErrorResponse(BaseModel):
    """
    Schema for all error responses in the API.

    Fields:
    - `result`: always `False`
    - `error_type`: short code/description of the error type
    - `error_message`: human‑readable description of the error
    """

    result: bool = False
    error_type: str
    error_message: str
