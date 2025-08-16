# api/main.py
import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("homecredit")

app = FastAPI(title="Home Credit API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ALLOW_ORIGINS", "*").split(",") if os.getenv("CORS_ALLOW_ORIGINS") else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", tags=["health"])
def root():
    return {"message": "Home Credit API", "env": os.getenv("ENV", "dev")}

# import tardif du router (évite import circulaire)
try:
    from api.routes.routes import router as clients_router
    app.include_router(clients_router)
    logger.info("Included router: api.routes.routes.router")
except Exception as e:
    logger.exception("Impossible d'inclure api.routes.routes.router : %s", e)
