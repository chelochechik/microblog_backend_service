from sqlalchemy import Column, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship

from backend.database import Base

# Many-to-many association table for followers.
# Contains pairs (follower_id, following_id).
followers_table = Table(
    "followers",
    Base.metadata,
    Column(
        "follower_id",
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "following_id",
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

# Many-to-many association table for likes.
# Contains pairs (user_id, tweet_id).
likes_table = Table(
    "likes",
    Base.metadata,
    Column(
        "user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    ),
    Column(
        "tweet_id",
        Integer,
        ForeignKey("tweets.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class User(Base):
    """
    Represents a user in the microblog system.
    A user can post tweets, follow other users, receive followers,
    and like tweets.

    Relationships:
    - `tweets`: all tweets belonging to this user
    - `followers`: users who follow this user
    - `following`: users this user is following
    - `likes`: tweets that this user has liked
    """

    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    api_key = Column(String(255), nullable=False)

    tweets = relationship("Tweet", back_populates="author")

    followers = relationship(
        "User",
        secondary=followers_table,
        primaryjoin=id == followers_table.c.following_id,
        secondaryjoin=id == followers_table.c.follower_id,
        back_populates="following",
    )

    following = relationship(
        "User",
        secondary=followers_table,
        primaryjoin=id == followers_table.c.follower_id,
        secondaryjoin=id == followers_table.c.following_id,
        back_populates="followers",
    )

    user_likes = relationship("Tweet", secondary=likes_table, back_populates="likes")


class Tweet(Base):
    """
    Represents a tweet posted by a user.
    Can have attached images and be liked by multiple users.

    Relationships:
    - `author`: the user who posted the tweet
    - `attachments`: zero or more images attached to this tweet
    - `likes_from`: users who liked this tweet
    """

    __tablename__ = "tweets"
    id = Column(Integer, primary_key=True)
    content = Column(
        String(280), nullable=False
    )  # 280 chars, like in X (former Twitter)
    author_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    author = relationship("User", back_populates="tweets")
    attachments = relationship(
        "Image", back_populates="tweet", cascade="all, delete-orphan"
    )
    likes = relationship("User", secondary=likes_table, back_populates="user_likes")


class Image(Base):
    """
    Represents an uploaded image attached to a tweet.
    Stores the URL/path and reference to the parent tweet.

    Relationships:
    - `tweet`: the tweet this image is attached to (or null)
    """

    __tablename__ = "images"
    id = Column(Integer, primary_key=True)
    url = Column(String(500), nullable=False)
    tweet_id = Column(
        Integer, ForeignKey("tweets.id", ondelete="CASCADE"), nullable=True
    )

    tweet = relationship("Tweet", back_populates="attachments")
