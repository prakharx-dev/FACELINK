"""MongoDB repositories with common async CRUD operations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorCollection, AsyncIOMotorDatabase
from pymongo import ReturnDocument


def without_id(document: dict[str, Any] | None) -> dict[str, Any] | None:
    if document is None:
        return None
    document.pop("_id", None)
    return document


class MongoRepository:
    """Small collection adapter used by domain-specific services."""

    def __init__(self, database: AsyncIOMotorDatabase, collection_name: str) -> None:
        self.collection: AsyncIOMotorCollection = database[collection_name]

    async def get_by_field(self, field: str, value: Any) -> dict[str, Any] | None:
        return without_id(await self.collection.find_one({field: value}))

    async def list(self, query: dict[str, Any] | None = None, *, page: int = 1, page_size: int = 20, sort: list[tuple[str, int]] | None = None) -> tuple[list[dict[str, Any]], int]:
        query = query or {}
        cursor = self.collection.find(query)
        if sort:
            cursor = cursor.sort(sort)
        total = await self.collection.count_documents(query)
        documents = [without_id(item) async for item in cursor.skip((page - 1) * page_size).limit(page_size)]
        return [item for item in documents if item is not None], total

    async def insert(self, document: dict[str, Any]) -> dict[str, Any]:
        result = await self.collection.insert_one(document)
        document["_id"] = result.inserted_id
        return without_id(document) or {}

    async def update_by_field(self, field: str, value: Any, changes: dict[str, Any]) -> dict[str, Any] | None:
        changes["updated_at"] = datetime.now(timezone.utc)
        result = await self.collection.find_one_and_update({field: value}, {"$set": changes}, return_document=ReturnDocument.AFTER)
        return without_id(result)

    async def delete_by_field(self, field: str, value: Any) -> bool:
        result = await self.collection.delete_one({field: value})
        return result.deleted_count == 1

    async def count(self, query: dict[str, Any] | None = None) -> int:
        return await self.collection.count_documents(query or {})

    async def aggregate(self, pipeline: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [without_id(item) or {} async for item in self.collection.aggregate(pipeline)]


def object_id(value: str) -> ObjectId | str:
    return ObjectId(value) if ObjectId.is_valid(value) else value
