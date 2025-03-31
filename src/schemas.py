from pydantic import BaseModel


class BaseUser(BaseModel):
    name: str


class BaseTweet(BaseModel):
    tweet_data: str
    tweet_media_ids: list[int | None]


class TweetIn(BaseModel):
    result: bool
    tweet_id: int


class TweetOut(BaseTweet):
    id: int
    likes: list[int | None]
