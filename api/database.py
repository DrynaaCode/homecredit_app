# api/database.py
import os
from pathlib import Path
from dotenv import load_dotenv, find_dotenv
from pymongo import MongoClient
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("homecredit.database")

# --- Cherche .env ---
dotenv_path = find_dotenv()
if dotenv_path:
    load_dotenv(dotenv_path)
    logger.info("Loaded .env via find_dotenv(): %s", dotenv_path)
else:
    # fallback: projet_root/.env (1 niveau au-dessus d'api/)
    candidate = Path(__file__).resolve().parents[0] / ".env"
    if candidate.exists():
        load_dotenv(str(candidate))
        logger.info("Loaded .env from explicit candidate: %s", candidate)
        dotenv_path = str(candidate)
    else:
        # fallback supplémentaire (parents[2])
        candidate2 = Path(__file__).resolve().parents[2] / ".env"
        if candidate2.exists():
            load_dotenv(str(candidate2))
            logger.info("Loaded .env from alternative candidate: %s", candidate2)
            dotenv_path = str(candidate2)
        else:
            logger.warning(".env not found by find_dotenv(); using environment or defaults. Looked at: %s, %s", candidate, candidate2)

# --- Lire les variables ---
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "homecredit")
COLLECTION_CLIENTS_ENV = os.getenv("COLLECTION_CLIENTS", "").strip()

logger.info("Mongo URI (preview): %s", MONGO_URI.split('@')[-1] if "@" in MONGO_URI else MONGO_URI)
logger.info("Configured DB_NAME: %s", DB_NAME)
if COLLECTION_CLIENTS_ENV:
    logger.info("Configured COLLECTION_CLIENTS: %s", COLLECTION_CLIENTS_ENV)

# --- Connexion MongoDB ---
client = MongoClient(MONGO_URI)
db = client[DB_NAME]
logger.info("Connected to DB: %s", DB_NAME)

# --- Choisir collection ---
def _choose_collection_or_fallback(db, preferred_name: str = ""):
    if preferred_name and preferred_name in db.list_collection_names():
        logger.info("Using collection from env: %s", preferred_name)
        return db[preferred_name]

    for candidate in ["client", "clients", "customers", "customer", "client_collection"]:
        if candidate in db.list_collection_names():
            logger.info("Auto-detected collection: %s", candidate)
            return db[candidate]

    for name in db.list_collection_names():
        if "client" in name.lower():
            logger.info("Found collection by substring match: %s", name)
            return db[name]

    fallback_name = preferred_name or "client"
    logger.warning("No existing collection detected. Falling back to using collection name '%s' (may be empty).", fallback_name)
    return db[fallback_name]

collection_clients = _choose_collection_or_fallback(db, COLLECTION_CLIENTS_ENV)

try:
    count = collection_clients.count_documents({})
except Exception:
    count = -1
logger.info("collection_clients set to '%s' (documents=%s)", collection_clients.name, count)
