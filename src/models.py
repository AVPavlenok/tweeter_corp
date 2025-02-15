from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, ForeignKey, String, Text, select, func
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import relationship, backref

from typing import Dict, Any

from .database import Base


class Follow(Base):
    __tablename__ = "follows"

    id = Column(Integer, primary_key=True)
    follower_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    followers = relationship(
        "User", back_populates="followers", foreign_keys=[follower_id]
    )
    following_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    followings = relationship(
        "User", back_populates="followings", foreign_keys=[following_id]
    )


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True)
    avatar = Column(String(250), nullable=True)
    followings = relationship(
        "Follow",
        lazy="joined",
        back_populates="followers",
        cascade="all, delete-orphan",
        foreign_keys=[Follow.follower_id],
    )
    followers = relationship(
        "Follow",
        lazy="joined",
        back_populates="followings",
        cascade="all, delete-orphan",
        foreign_keys=[Follow.following_id],
    )

    def __repr__(self):
        return f'User id = {self.id}, name = {self.name}'

    def to_json(self) -> Dict[str, Any]:
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}


class Media(Base):
    __tablename__ = "medias"

    id = Column(Integer, primary_key=True)
    file = Column(String, nullable=False)
    tweet_id = Column(Integer, ForeignKey("tweets.id"), default=None)

    def __repr__(self):
        return f'File id = {self.id}, file = {self.file}'

    def to_json(self) -> Dict[str, Any]:
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}


class Like(Base):
    __tablename__ = "likes"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    tweet_id = Column(Integer, ForeignKey("tweets.id"), nullable=False)

    user = relationship("User", lazy="joined")
    # tweet = relationship("Tweet", back_populates="likes")

    def to_json(self) -> Dict[str, Any]:
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}


class Tweet(Base):
    __tablename__ = "tweets"

    id = Column(Integer, primary_key=True)
    content = Column(Text, nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    time_posted = Column(DateTime, default=datetime.now())

    author = relationship("User", lazy="joined")
    medias = relationship("Media", lazy="joined", cascade="all")
    likes = relationship("Like", lazy="joined", cascade="all")

    @hybrid_property
    def count_likes(self):
        return len(self.likes)

    @count_likes.expression
    def count_likes(self):
        return select(func.count(Like.id)).where(Like.tweet_id == self.id)

    def to_json(self) -> Dict[str, Any]:
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}
