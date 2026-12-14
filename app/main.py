"""FastAPI application entry point.

Run locally:  uvicorn app.main:app --reload
Interactive docs: http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import Base, SessionLocal, engine
from .routers import cart, categories, orders, products
from .seed import seed

Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Seed sample products on startup if the database is empty."""
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="E-Commerce API",
    description="Products, categories, cart, checkout and orders. "
                "Cart/order identity via X-User-Id header; writes via X-Admin-Key.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(categories.router)
app.include_router(products.router)
app.include_router(cart.router)
app.include_router(orders.router)


@app.get("/", tags=["health"])
def root():
    return {"service": "E-Commerce API", "docs": "/docs", "health": "/health"}


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
