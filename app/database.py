import certifi
import motor.motor_asyncio
from decouple import config
from fastapi import HTTPException, status
from pymongo.errors import PyMongoError

MONGODB_URL = config("MONGODB_URL", default="mongodb://localhost:27017")
DB_NAME = config("DB_NAME", default="smart_task_board")

client = None
db = None


async def connect_db():
    global client, db
    # Use certifi CA bundle for SSL — fixes TLS errors on Vercel / serverless
    client = motor.motor_asyncio.AsyncIOMotorClient(
        MONGODB_URL,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=10000,
        connectTimeoutMS=10000,
    )
    try:
        await client.admin.command("ping")
    except PyMongoError as exc:
        print(f"WARNING: MongoDB connection failed: {exc}")
        client = None
        db = None
        return  # Don't crash — let the app start; endpoints will return 503

    db = client[DB_NAME]

    # Create indexes for performance
    await db.users.create_index("email", unique=True)
    await db.users.create_index("username", unique=True)
    await db.tasks.create_index("owner_id")
    await db.activity_logs.create_index("task_id")
    await db.activity_logs.create_index("performed_by")
    await db.activity_logs.create_index("created_at")

    print(f"Connected to MongoDB: {DB_NAME}")


async def close_db():
    global client
    if client:
        client.close()
        print("MongoDB connection closed")


def get_db():
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not available. Please try again shortly.",
        )
    return db
