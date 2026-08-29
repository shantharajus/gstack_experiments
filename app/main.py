from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import accounts

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Local Bank-Style Customer Account Manager")

# Explicit origin allowlist, not a wildcard -- the frontend is served
# separately (see README) on a different port than the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(accounts.router)
