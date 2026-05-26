from fastapi import HTTPException

from backend.schemas import ErrorResponse


class UserNotFound(HTTPException):
    """
    Raised when the requested user does not exist.
    """
    def __init__(self):
        super().__init__(
            status_code=404,
            detail=ErrorResponse(
                error_type="Not found", error_message="User not found"
            ).model_dump(),
        )


class InvalidAPIKey(HTTPException):
    """
    Raised when the provided API key is invalid.
    """
    def __init__(self):
        super().__init__(
            status_code=401,
            detail=ErrorResponse(
                error_type="No access", error_message="Invalid api key"
            ).model_dump(),
        )


class MissingFiles(HTTPException):
    """
    Raised when one or more media files are missing.
    """
    def __init__(self):
        super().__init__(
            status_code=404,
            detail=ErrorResponse(
                error_type="Not found",
                error_message="One or more media files not found",
            ).model_dump(),
        )


class FileNotImage(HTTPException):
    """
    Raised when the uploaded file is not an image.
    """
    def __init__(self):
        super().__init__(
            status_code=400,
            detail=ErrorResponse(
                error_type="Bad request",
                error_message="File must be an image",
            ).model_dump(),
        )


class TweetNotFound(HTTPException):
    """
    Raised when the requested tweet does not exist.
    """
    def __init__(self):
        super().__init__(
            status_code=404,
            detail=ErrorResponse(
                error_type="Not found", error_message="Tweet not found"
            ).model_dump(),
        )


class TweetNotLiked(HTTPException):
    """
    Raised when the user has not liked the tweet.
    """
    def __init__(self):
        super().__init__(
            status_code=404,
            detail=ErrorResponse(
                error_type="Tweet not liked",
                error_message="User did not like this tweet",
            ).model_dump(),
        )


class NotFollowYourself(HTTPException):
    """
    Raised when a user tries to follow themselves.
    """
    def __init__(self):
        super().__init__(
            status_code=400,
            detail=ErrorResponse(
                error_type="Bad request", error_message="You cannot follow yourself"
            ).model_dump(),
        )


class UserAlreadyFollowed(HTTPException):
    """
    Raised when the user already follows the target user.
    """
    def __init__(self):
        super().__init__(
            status_code=400,
            detail=ErrorResponse(
                error_type="Bad request", error_message="You already follow this user"
            ).model_dump(),
        )


class UserNotFollowed(HTTPException):
    """
    Raised when a user tries to unfollow the user which is not followed.
    """
    def __init__(self):
        super().__init__(
            status_code=404,
            detail=ErrorResponse(
                error_type="User not followed",
                error_message="You don't follow this user",
            ).model_dump(),
        )
