import os
from functools import lru_cache
from typing import Any

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase


_INMEM: dict[str, dict[str, dict[str, Any]]] = {
    "documents": {},
    "verifications": {},
    "public_verifications": {},
}


def _use_inmem() -> bool:
    # Explicit toggle for no-Docker/no-Mongo demos
    v = (os.getenv("DEMO_INMEM_DB", "") or "").strip().lower()
    return v in {"1", "true", "yes", "on"}


@lru_cache(maxsize=1)
def _mongo_client() -> AsyncIOMotorClient:
    url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    return AsyncIOMotorClient(url, uuidRepresentation="standard")


def get_database() -> AsyncIOMotorDatabase:
    db_name = os.getenv("MONGODB_DB", "propchain")
    return _mongo_client()[db_name]


async def ensure_indexes() -> None:
    if _use_inmem():
        return
    db = get_database()
    await db["documents"].create_index("document_id", unique=True)
    await db["verifications"].create_index("verification_id", unique=True)
    await db["verifications"].create_index("document_id")
    await db["public_verifications"].create_index("tx_hash", unique=True)


async def upsert_document(doc: dict[str, Any]) -> None:
    if _use_inmem():
        _INMEM["documents"][doc["document_id"]] = dict(doc)
        return
    db = get_database()
    try:
        await db["documents"].update_one(
            {"document_id": doc["document_id"]},
            {"$set": doc},
            upsert=True,
        )
    except Exception:
        _INMEM["documents"][doc["document_id"]] = dict(doc)


async def get_document(document_id: str) -> dict[str, Any] | None:
    if _use_inmem():
        return _INMEM["documents"].get(document_id)
    db = get_database()
    try:
        return await db["documents"].find_one({"document_id": document_id}, {"_id": 0})
    except Exception:
        return _INMEM["documents"].get(document_id)


async def patch_document(document_id: str, fields: dict[str, Any]) -> None:
    """Merge fields into an existing document (e.g. output language chosen at verify time)."""
    if not fields:
        return
    if _use_inmem():
        d = _INMEM["documents"].get(document_id)
        if d:
            d.update(fields)
            _INMEM["documents"][document_id] = d
        return
    db = get_database()
    try:
        await db["documents"].update_one({"document_id": document_id}, {"$set": fields})
    except Exception:
        d = _INMEM["documents"].get(document_id)
        if d:
            d.update(fields)
            _INMEM["documents"][document_id] = d


async def upsert_verification(rec: dict[str, Any]) -> None:
    if _use_inmem():
        _INMEM["verifications"][rec["verification_id"]] = dict(rec)
        return
    db = get_database()
    try:
        await db["verifications"].update_one(
            {"verification_id": rec["verification_id"]},
            {"$set": rec},
            upsert=True,
        )
    except Exception:
        _INMEM["verifications"][rec["verification_id"]] = dict(rec)


async def get_verification(verification_id: str) -> dict[str, Any] | None:
    if _use_inmem():
        return _INMEM["verifications"].get(verification_id)
    db = get_database()
    try:
        return await db["verifications"].find_one({"verification_id": verification_id}, {"_id": 0})
    except Exception:
        return _INMEM["verifications"].get(verification_id)


async def set_module_status(verification_id: str, module_key: str, status: str, timestamp: str | None = None) -> None:
    if _use_inmem():
        v = _INMEM["verifications"].get(verification_id) or {}
        v.setdefault("modules", {})[module_key] = status
        if timestamp is not None:
            v.setdefault("module_timestamps", {})[module_key] = timestamp
        _INMEM["verifications"][verification_id] = v
        return
    db = get_database()
    update: dict[str, Any] = {f"modules.{module_key}": status}
    if timestamp is not None:
        update[f"module_timestamps.{module_key}"] = timestamp
    try:
        await db["verifications"].update_one({"verification_id": verification_id}, {"$set": update})
    except Exception:
        v = _INMEM["verifications"].get(verification_id) or {}
        v.setdefault("modules", {})[module_key] = status
        if timestamp is not None:
            v.setdefault("module_timestamps", {})[module_key] = timestamp
        _INMEM["verifications"][verification_id] = v


async def save_results(verification_id: str, results: dict[str, Any]) -> None:
    if _use_inmem():
        v = _INMEM["verifications"].get(verification_id) or {}
        v["results"] = results
        _INMEM["verifications"][verification_id] = v
        return
    db = get_database()
    try:
        await db["verifications"].update_one(
            {"verification_id": verification_id},
            {"$set": {"results": results}},
        )
    except Exception:
        v = _INMEM["verifications"].get(verification_id) or {}
        v["results"] = results
        _INMEM["verifications"][verification_id] = v


async def set_status(verification_id: str, status: str, timestamp_field: str | None = None, timestamp: str | None = None) -> None:
    if _use_inmem():
        v = _INMEM["verifications"].get(verification_id) or {}
        v["status"] = status
        if timestamp_field and timestamp:
            v[timestamp_field] = timestamp
        _INMEM["verifications"][verification_id] = v
        return
    db = get_database()
    update: dict[str, Any] = {"status": status}
    if timestamp_field and timestamp:
        update[timestamp_field] = timestamp
    try:
        await db["verifications"].update_one({"verification_id": verification_id}, {"$set": update})
    except Exception:
        v = _INMEM["verifications"].get(verification_id) or {}
        v["status"] = status
        if timestamp_field and timestamp:
            v[timestamp_field] = timestamp
        _INMEM["verifications"][verification_id] = v


async def upsert_public_verification(tx_hash: str, payload: dict[str, Any]) -> None:
    if _use_inmem():
        _INMEM["public_verifications"][tx_hash] = dict(payload)
        return
    db = get_database()
    try:
        await db["public_verifications"].update_one({"tx_hash": tx_hash}, {"$set": payload}, upsert=True)
    except Exception:
        _INMEM["public_verifications"][tx_hash] = dict(payload)


async def get_public_verification(tx_hash: str) -> dict[str, Any] | None:
    if _use_inmem():
        return _INMEM["public_verifications"].get(tx_hash)
    db = get_database()
    try:
        return await db["public_verifications"].find_one({"tx_hash": tx_hash}, {"_id": 0})
    except Exception:
        return _INMEM["public_verifications"].get(tx_hash)

