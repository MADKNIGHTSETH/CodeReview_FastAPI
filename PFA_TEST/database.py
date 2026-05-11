from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional
import os

MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME: str = os.getenv("DB_NAME", "codereview")

client: Optional[AsyncIOMotorClient] = None


def get_database() -> AsyncIOMotorDatabase:
    if client is None:
        raise RuntimeError("Database not connected. Call connect_db() first.")
    return client[DB_NAME]


async def connect_db() -> None:
    global client
    client = AsyncIOMotorClient(MONGO_URI)
    # Verify connection
    await client.admin.command("ping")
    print(f"[DB] Connected to MongoDB at {MONGO_URI} — database: '{DB_NAME}'")


async def close_db() -> None:
    global client
    if client:
        client.close()
        print("[DB] MongoDB connection closed.")
