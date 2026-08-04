import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.database import Base, engine
from src.routers import tickets

logging.basicConfig(level=logging.INFO)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Intelligent Customer Support System",
    description="Ticket import, storage, and rule-based auto-classification API.",
    version="1.0.0",
)

# Allows the Vite dev server (and any other local front-end) to call the API directly.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tickets.router)


@app.get("/health")
def health():
    return {"status": "ok"}
