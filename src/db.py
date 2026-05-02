"""MongoDB client + collection accessors. The ONLY place that imports pymongo."""

from __future__ import annotations

from functools import lru_cache

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

from src.config import Config


@lru_cache(maxsize=1)
def _client() -> MongoClient:
    cfg = Config.load()
    return MongoClient(cfg.mongodb_uri, appname="duerecourse")


def db() -> Database:
    cfg = Config.load()
    return _client()[cfg.mongodb_db]


def corpus_chunks() -> Collection:
    return db()["corpus_chunks"]


def cases() -> Collection:
    return db()["cases"]


def lg_checkpoints() -> Collection:
    return db()["lg_checkpoints"]


def ping() -> bool:
    """Returns True if MongoDB responds. Used by `dr diag`."""
    _client().admin.command("ping")
    return True
