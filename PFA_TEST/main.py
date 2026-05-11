from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from database import connect_db, close_db
from controllers.analysis_controller import router as analysis_router


# ── Lifespan ───────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()


# ── App ────────────────────────────────────────────────────────────────────────

app = FastAPI(title="CodeReview Service", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analysis_router)


# ── Dashboard ──────────────────────────────────────────────────────────────────
# Serves index.html at http://localhost:8000

@app.get("/", include_in_schema=False)
async def dashboard():
    html_path = Path(__file__).parent / "index.html"
    return FileResponse(html_path)


# ── Health ─────────────────────────────────────────────────────────────────────

@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok"}


# ── Dev runner ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)