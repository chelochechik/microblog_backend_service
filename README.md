# Microblog Backend Service

This is a learning project, representing the backend service for a simple social network where users can post tweets, upload images, like posts, and follow other users. The project is built with FastAPI and uses SQLAlchemy ORM for database access, Pydantic for request and response validation, and PostgreSQL as the main database.
Frontend was taken as is (fixed), and backend was developed in accordance with the frontend and requirements. The project is deployed in three Docker containers (backend, frontend, DB). The frontend is served by Nginx, which handles static and media files via volumes and proxies API requests to the backend.
Swagger/OpenAPI documentation available at http://localhost:8000/docs when the project is deployed.

## Technologies

- Python 3.12+
- FastAPI
- SQLAlchemy 2.0 (async ORM)nd
- Pydantic v2
- PostgreSQL 15+
- asyncpg
- aiofiles (async file handling)
- Uvicorn (ASGI server)
- Docker & Docker Compose
- pytest, pytest-asyncio, pytest-cov (testing)

## Running Project
1. Install dependencies
   ```bash
   pip install -r requirements.txt
   ```
2. Set up environment variables  
Create a `.env` file in the project root according to the `.env.template`.

3. Up Docker Compose containers
   ```bash
   docker compose up -d --build
   ```

Once the project deployed:
- frontend is available at http://localhost:3000/
- the Swagger/OpenAPI documentation is available at http://localhost:8000/docs

**Note:**
For manual testing, when the project is deployed for the first time:  
- a database with data is created by the script;
- the /media/ directory with several pictures is already in the root of the project.
---
## Running Tests
1. Install dependencies
   ```bash
   pip install -r requirements-dev.txt
   ```
2. Run tests with coverage
   ```bash
   pytest --cov=. tests/
   ```
**Note:** 
Tests use an in-memory SQLite database configured in `tests/conftest.py`, so they don't require a running PostgreSQL instance.
---

## Project API: ORM Models

### `followers_table` – followers (many-to-many)

```python
followers_table = Table(
    'followers',
    Base.metadata,
    Column('follower_id', Integer, ForeignKey('users.id', ondelete="CASCADE"), primary_key=True),
    Column('following_id', Integer, ForeignKey('users.id', ondelete="CASCADE"), primary_key=True)
)
```

- Represents a **many‑to‑many** relationship between users.
- A row `(follower_id, following_id)` means: user `follower_id` follows user `following_id`.
- If a user is deleted, all their follower rows are removed (`ON DELETE CASCADE`).

---

### `likes_table` – likes (many-to-many)

```python
likes_table = Table(
    'likes',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id', ondelete="CASCADE"), primary_key=True),
    Column('tweet_id', Integer, ForeignKey('tweets.id', ondelete="CASCADE"), primary_key=True)
)
```

- Represents which users have liked which tweets.
- A row `(user_id, tweet_id)` means: user `user_id` likes tweet `tweet_id`.
- If a user or tweet is deleted, the likes are removed (`ON DELETE CASCADE`).

---

### `User` – user account

```python
class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    api_key = Column(String(255), nullable=False)

    tweets = relationship("Tweet", back_populates="author")
    followers = relationship(...)
    following = relationship(...)
    likes = relationship("Tweet", secondary=likes_table, back_populates="likes_from")
```

**Fields:**

- `id`: primary key.
- `name`: unique username (1–100 characters).
- `api_key`: authentication key used in the `api‑key` header.

**Relationships:**

- `tweets`: all tweets authored by this user.
- `followers`: users who follow this user.
- `following`: users this user is following.
- `likes`: tweets that this user has liked.

---

### `Tweet` – a post

```python
class Tweet(Base):
    __tablename__ = "tweets"
    id = Column(Integer, primary_key=True)
    content = Column(String(280), nullable=False)  # like X (Twitter)
    author_id = Column(Integer, ForeignKey('users.id', ondelete="CASCADE"), nullable=False)

    author = relationship("User", back_populates="tweets")
    images = relationship("Image", back_populates="tweet", cascade="all, delete-orphan")
    likes_from = relationship("User", secondary=likes_table, back_populates="likes")
```

**Fields:**

- `id`: primary key.
- `content`: text of the tweet (up to 280 characters).
- `author_id`: foreign key to `users.id`.

**Relationships:**

- `author`: the user who posted this tweet.
- `images`: zero or more images attached to this tweet (deleted if the tweet is deleted).
- `likes_from`: users who have liked this tweet.

---

### `Image` – uploaded image

```python
class Image(Base):
    __tablename__ = "images"
    id = Column(Integer, primary_key=True)
    url = Column(String(500), nullable=False)
    tweet_id = Column(Integer, ForeignKey('tweets.id', ondelete="CASCADE"), nullable=True)

    tweet = relationship("Tweet", back_populates="images")
```

**Fields:**

- `id`: primary key.
- `url`: path/URL to access the image (for example, `/uploads/1/photo.jpg`).
- `tweet_id`: optional foreign key to the tweet this image is attached to.

**Relationship:**

- `tweet`: the `Tweet` this image belongs to (or `None` if it’s not attached to any tweet).

---

## Project API: Pydantic Schemas

### Input schemas

#### `TweetIn` – create tweet

```python
class TweetIn(BaseModel):
    tweet_data: str = Field(..., min_length=1, max_length=280)
    tweet_media_ids: Optional[List[int]] = Field(default=None)
```

- Used in `POST /api/tweets`.
- `tweet_data`: the text of the tweet (1–280 characters).
- `tweet_media_ids`: list of `Image` IDs to attach. If any `id` is missing, the request fails with `404`.

---

### Output schemas

#### `TweetPosted` – create tweet result

```python
class TweetPosted(BaseModel):
    result: bool = True
    tweet_id: int
```

- Response from `POST /api/tweets`.
- `result`: always `True` if the tweet was successfully created.
- `tweet_id`: ID of the created tweet (useful for clients, tests, redirects).

---

#### `ImageOut` – image metadata

```python
class ImageOut(BaseModel):
    id: int
    url: str
```

- Response from `POST /api/medias`.
- `id`: image ID.
- `url`: URL path where the image can be accessed.

---

#### `TweetOut` – single tweet in list

```python
class TweetOut(BaseModel):
    id: int
    content: str
    images: List[str]
    author: 'UserListIn'
    likes_from: List['UserListIn']
```

- One tweet in the response from `GET /api/tweets`.
- `images`: list of image URLs (strings).
- `author`: brief info about the author (`UserListIn`).
- `likes_from`: list of users who liked this tweet (`UserListIn`).

---

#### `TweetListOut` – list of tweets

```python
class TweetListOut(BaseModel):
    result: bool = True
    tweets: List[TweetOut]
```

- Response from `GET /api/tweets`.
- `tweets`: list of `TweetOut` objects.

---

#### `UserListIn` – minimal user (ID + name)

```python
class UserListIn(BaseModel):
    id: int
    name: str
```

- Used inside `TweetOut`, `UserProfile`, and similar schemas.
- Does not include detailed follower data, only identity.

---

#### `UserProfile` – full user profile

```python
class UserProfile(BaseModel):
    id: int
    name: str
    followers: List[UserListIn]
    following: List[UserListIn]
```

- Used inside `UserOut`.
- `followers`: users who follow this user.
- `following`: users this user is following.

---

#### `UserOut` – user info wrapper

```python
class UserOut(BaseModel):
    result: bool = True
    user: UserProfile
```

- Response from `GET /api/users/me` and `GET /api/users/{user_id}`.
- `user`: full profile info about the requested user.

---

#### `ErrorResponse` – error responses

```python
class ErrorResponse(BaseModel):
    result: bool = False
    error_type: str
    error_message: str
```

- Used in all `4xx` and some `5xx` responses.
- Example: `{"result": false, "error_type": "Not found", "error_message": "User not found"}`.

---

## Project API: Usage Notes

- All **relationships** (`User.followers`, `User.following`, `Tweet.likes_from`, etc.) are **eagerly loaded** in routes to avoid lazy‑loading issues in async context.
- All **API routes**:
  - Use `api‑key` header for authentication.
  - Return either:
    - `result: true` for successful operations, or
    - `ErrorResponse` for errors.
- All **uploads** (`POST /api/medias`) store files on disk and create a record in the `images` table.