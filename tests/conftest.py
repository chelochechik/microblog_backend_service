import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

import backend.app as main
from backend.database import Base
from backend.models import Tweet, User

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def engine():
    test_engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield test_engine

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await test_engine.dispose()


@pytest_asyncio.fixture
async def db_session(engine):
    async_session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with async_session_factory() as session:
        yield session
        await session.rollback()
        await session.close()


@pytest_asyncio.fixture
async def app(db_session):
    async def override_get_db():
        yield db_session

    main.app.dependency_overrides[main.get_db] = override_get_db
    yield main.app
    main.app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def client(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


@pytest_asyncio.fixture
async def auth_headers():
    return {"api-key": "test"}


@pytest_asyncio.fixture
async def create_data(db_session):
    user_1 = User(id=1, name="Vasya", api_key="test")
    user_2 = User(id=2, name="Petya", api_key="petya")
    user_3 = User(id=3, name="Kolya", api_key="kolya")
    user_4 = User(id=4, name="Masha", api_key="masha")

    # tweet_1 from user_1, tweet_2 and tweet_3 from user_1, tweet_4 from user_3
    tweet_1 = Tweet(id=1, content="tweet from vasya", author_id=1)
    tweet_2 = Tweet(id=2, content="less popular tweet from petya", author_id=2)
    tweet_3 = Tweet(id=3, content="more popular tweet from petya", author_id=2)
    tweet_4 = Tweet(id=4, content="tweet from kolya", author_id=3)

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
        [user_1, user_2, user_3, user_4, tweet_1, tweet_2, tweet_3, tweet_4]
    )
    await db_session.commit()

    return {
        "user_1": user_1,
        "user_2": user_2,
        "user_3": user_3,
        "user_4": user_4,
        "tweet_1": tweet_1,
        "tweet_2": tweet_2,
        "tweet_3": tweet_3,
        "tweet_4": tweet_4,
    }
