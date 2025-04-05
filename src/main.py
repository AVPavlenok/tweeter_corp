import os
import random
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, UploadFile
from sqlalchemy import delete, desc
from sqlalchemy.future import select

from src.database import engine, session
from src.models import Base, Follow, Like, Media, Tweet, User
from src.schemas import BaseTweet, TweetIn


def create_app(engine, session):
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with engine.begin():
            await load_demo_db(db_session=session)
        yield
        await session.close()
        await engine.dispose()

    app = FastAPI(lifespan=lifespan)

    @app.get("/")
    def hello_world():
        return "Hello World!", 200

    @app.post("/api/tweets")
    async def tweets(tweet: BaseTweet, request: Request) -> dict:
        if request.headers.get("Api-Key") == 'test':
            client = 2
        else:
            client = int(request.headers.get("Api-Key"))
        new_tweet = Tweet(content=tweet.tweet_data, author_id=client)
        async with session.begin():
            medias = await session.execute(
                select(Media).where(Media.id.in_(tweet.tweet_media_ids))
            )
            medias_list = medias.scalars().all()
            new_tweet.medias = medias_list
            session.add(new_tweet)
        return {"result": True, "tweet_id": new_tweet.id}


    @app.post("/api/medias")
    async def medias(request: Request, file: UploadFile):
        if request.headers.get("Api-Key") == 'test':
            client = 2
        else:
            client = int(request.headers.get("Api-Key"))
        file_dir = os.path.join(os.curdir, "media", str(client))
        if not os.path.exists(file_dir):
            os.makedirs(file_dir)
        file_path = os.path.join(file_dir, file.filename)
        if os.path.exists(file_path):
            random_syms = [random.choice("abcdefghijklmnop") for _ in range(6)]
            random_text = "".join(random_syms)
            new_file_name = random_text + "_" + file.filename
            file_path = os.path.join(file_dir, new_file_name)
        file_body = await file.read()
        with open(file_path, mode="wb") as file:
            file.write(file_body)

        new_media = Media(file=file_path)
        async with session.begin():
            session.add(new_media)

        return {"result": True, "media_id": new_media.id}

    @app.delete("/api/tweets/{tweet_id}")
    async def tweets(tweet_id: int, request: Request):
        if request.headers.get("Api-Key") == 'test':
            client = 2
        else:
            client = int(request.headers.get("Api-Key"))
        async with session.begin():
            deleted_tweet = await session.execute(
                select(Tweet).where(Tweet.id == tweet_id, Tweet.author_id == client)
            )
            await session.delete(deleted_tweet.unique().scalars().one_or_none())
            if not deleted_tweet:
                return {
                    "result": False,
                    "error_type": "TweetOwnerError",
                    "error_message": "You can not delete this tweet",
                }
        return {"result": True}

    @app.post("/api/tweets/{tweet_id}/likes")
    async def likes(tweet_id: int, request: Request):
        if request.headers.get("Api-Key") == 'test':
            client = 2
        else:
            client = int(request.headers.get("Api-Key"))
        async with session.begin():
            is_like = await session.execute(
                select(Like).where(Like.user_id == client, Like.tweet_id == tweet_id)
            )
        if is_like.unique().scalars().all():
            return {
                "result": False,
                "error_type": "LikesExistsError",
                "error_message": "This like is already exists.",
            }
        new_like = Like(user_id=client, tweet_id=tweet_id)
        async with session.begin():
            session.add(new_like)

        return {"result": True}

    @app.delete("/api/tweets/{tweet_id}/likes")
    async def likes(tweet_id: int, request: Request):
        if request.headers.get("Api-Key") == 'test':
            client = 2
        else:
            client = int(request.headers.get("Api-Key"))
        async with session.begin():
            deleted_like = await session.execute(
                select(Like).where(Like.tweet_id == tweet_id, Like.user_id == client)
            )
            await session.delete(deleted_like.unique().scalars().one_or_none())

        return {"result": True}

    @app.post("/api/users/{user_id}/follow")
    async def follows(user_id: int, request: Request):
        if request.headers.get("Api-Key") == 'test':
            client = 2
        else:
            client = int(request.headers.get("Api-Key"))
        if user_id == client:
            return {
                "result": False,
                "error_type": "FollowError",
                "error_message": "You can follow yourself",
            }

        async with session.begin():
            new_follower = Follow(follower_id=client, following_id=user_id)
            session.add(new_follower)

        return {"result": True}

    @app.delete("/api/users/{user_id}/follow")
    async def follows(user_id: int, request: Request):
        if request.headers.get("Api-Key") == 'test':
            client = 2
        else:
            client = int(request.headers.get("Api-Key"))
        if user_id == client:
            return {
                "result": False,
                "error_type": "FollowError",
                "error_message": "You can unfollow yourself",
            }
        async with session.begin():
            unfollow = await session.execute(
                select(Follow).where(
                    Follow.follower_id == client, Follow.following_id == user_id
                )
            )
            await session.delete(unfollow.unique().scalars().one_or_none())

        return {"result": True}

    @app.get("/api/tweets")
    async def tweets(request: Request):
        if not request.headers.get("Api-Key"):
            return {
                "result": False,
                "error_type": "ApiKeyError",
                "error_message": "There's not Api-key in request",
                "body": request.headers.get("Api-Key")
            }
        if request.headers.get("Api-Key") == 'test':
            client = 2
        else:
            client = int(request.headers.get("Api-Key"))
        async with session.begin():
            follows = await session.execute(
                select(Follow.following_id).where(Follow.follower_id == client)
            )
            follow_list = follows.scalars().all()
        async with session.begin():
            tweets = await session.execute(
                select(Tweet)
                .where(Tweet.author_id.in_(follow_list))
                .order_by(desc(Tweet.count_likes))
            )
            tweet_list = tweets.unique().scalars().all()
        return {
            "result": True,
            "tweets": [
                {
                    "id": item.id,
                    "content": item.content,
                    "attachments": [med.file for med in item.medias],
                    "author": {"id": item.author.id, "name": item.author.name},
                    "likes": [
                        {"id": like.user.id, "name": like.user.name}
                        for like in item.likes
                    ],
                }
                for item in tweet_list
            ],
        }

    @app.get("/api/users/me")
    async def users(request: Request):
        if request.headers.get("Api-Key") == 'test':
            client = 2
        else:
            client = int(request.headers.get("Api-Key"))
        async with session.begin():
            user_row = await session.execute(select(User).where(User.id == client))
            user = user_row.unique().scalars().one()
        async with session.begin():
            followers = await session.execute(
                select(User).where(
                    User.id.in_([fol.follower_id for fol in user.followers])
                )
            )
            followers_lisr = followers.unique().scalars().all()
        async with session.begin():
            followings = await session.execute(
                select(User).where(
                    User.id.in_([fol.following_id for fol in user.followings])
                )
            )
            followings_lisr = followings.unique().scalars().all()

        return {
            "result": True,
            "user": {
                "id": user.id,
                "name": user.name,
                "followers": [
                    {"id": fol.id, "name": fol.name} for fol in followers_lisr
                ],
                "followings": [
                    {"id": fol.id, "name": fol.name} for fol in followings_lisr
                ],
            },
        }

    @app.get("/api/users/{user_id}")
    async def users(user_id: int):
        async with session.begin():
            user_row = await session.execute(select(User).where(User.id == user_id))
            user = user_row.unique().scalars().one()
        async with session.begin():
            followers = await session.execute(
                select(User).where(
                    User.id.in_([fol.follower_id for fol in user.followers])
                )
            )
            followers_lisr = followers.unique().scalars().all()
        async with session.begin():
            followings = await session.execute(
                select(User).where(
                    User.id.in_([fol.following_id for fol in user.followings])
                )
            )
            followings_lisr = followings.unique().scalars().all()

        return {
            "result": True,
            "user": {
                "id": user.id,
                "name": user.name,
                "followers": [
                    {"id": fol.id, "name": fol.name} for fol in followers_lisr
                ],
                "followings": [
                    {"id": fol.id, "name": fol.name} for fol in followings_lisr
                ],
            },
        }

    return app


application = create_app(engine=engine, session=session)


async def load_demo_db(db_session):
    async with db_session.begin():
        users = await db_session.execute(select(User))
        is_users = users.unique().scalars().all()
        if not is_users:
            db_session.add_all(
                [
                    User(name="Anna"),
                    User(name="Ben"),
                    User(name="Sophia"),
                    Media(file="./media/1/3.png"),
                ]
            )
    async with db_session.begin():
        tweets = await db_session.execute(select(Tweet))
        is_tweets = tweets.unique().scalars().all()
        if not is_tweets:
            db_session.add_all(
                [
                    Tweet(content="First tweet by user=1", author_id=1),
                    Tweet(content="Second tweet by user=1", author_id=1),
                    Tweet(content="Third tweet by user=1", author_id=1),
                    Tweet(content="Fourth tweet by user=2", author_id=2),
                    Tweet(content="Fifth tweet by user=2", author_id=2),
                    Tweet(content="Sixth tweet by user=2", author_id=2),
                    Tweet(content="Seventh tweet by user=3", author_id=3),
                    Tweet(content="Eighth tweet by user=3", author_id=3),
                    Tweet(content="Ninth tweet by user=3", author_id=3),
                ]
            )
    async with db_session.begin():
        likes = await db_session.execute(select(Like))
        is_likes = likes.unique().scalars().all()
        if not is_likes:
            db_session.add_all(
                [
                    Like(tweet_id=4, user_id=1),
                    Like(tweet_id=8, user_id=1),
                    Like(tweet_id=2, user_id=2),
                    Like(tweet_id=8, user_id=2),
                    Like(tweet_id=1, user_id=3),
                    Like(tweet_id=4, user_id=3),
                    Like(tweet_id=8, user_id=3),
                    Follow(follower_id=1, following_id=2),
                    Follow(follower_id=1, following_id=3),
                    Follow(follower_id=2, following_id=1),
                    Follow(follower_id=2, following_id=3),
                    Follow(follower_id=3, following_id=2),
                    Follow(follower_id=3, following_id=1),
                ]
            )
