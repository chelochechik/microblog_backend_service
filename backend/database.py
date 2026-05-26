import os
from typing import Any, AsyncGenerator, Type

from dotenv import find_dotenv, load_dotenv
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

DB_LOGIN = os.getenv("DB_LOGIN")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")
DATABASE_URL = f"postgresql+asyncpg://{DB_LOGIN}:{DB_PASSWORD}@db:5432/{DB_NAME}"

engine = create_async_engine(DATABASE_URL, echo=True)

async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

Base: Type[Any] = declarative_base()


async def create_data(db_session: AsyncSession):
    # check if data already exist
    from backend.models import Image, Tweet, User

    existing_tweet = await db_session.execute(select(Tweet).limit(1))
    if existing_tweet.scalar_one_or_none() is not None:
        print("Test data already exists, skipping insertion.")
        return

    user_1 = User(name="Vasya", api_key="test")
    user_2 = User(name="Petya", api_key="petya")
    user_3 = User(name="Kolya", api_key="kolya")
    user_4 = User(name="Masha", api_key="masha")

    # tweet_1 from user_1, tweet_2 and tweet_3 from user_1, tweet_4 from user_3
    tweet_1 = Tweet(content="tweet from vasya", author_id=1)
    tweet_2 = Tweet(content="less popular tweet from petya", author_id=2)
    tweet_3 = Tweet(content="more popular tweet from petya", author_id=2)
    tweet_4 = Tweet(content="tweet from kolya", author_id=3)

    image_1 = Image(url="/media/1/boolean.png", tweet_id=1)
    image_2 = Image(url="/media/1/screenshot.png", tweet_id=1)
    image_3 = Image(url="/media/2/table.png", tweet_id=2)

    # tweet_4 gets 2 likes (most popular), tweet_3 gets 1 like (less popular),
    # tweet_2 gets no likes (least popular)
    tweet_1.likes.append(user_1)
    tweet_3.likes.append(user_1)
    tweet_4.likes.append(user_1)
    tweet_4.likes.append(user_2)

    # user_1 follows user_2 and user_3
    user_1.following.append(user_2)
    user_1.following.append(user_3)

    db_session.add_all(
        [
            user_1,
            user_2,
            user_3,
            user_4,
            tweet_1,
            tweet_2,
            tweet_3,
            tweet_4,
            image_1,
            image_2,
            image_3,
        ]
    )
    await db_session.commit()


async def initialize_db_with_data():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as session:
        await create_data(session)
    print("Tables created and test data added.")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session
