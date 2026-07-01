"""FastAPI application entry point for Ditto Studio."""

from fastapi import FastAPI

app = FastAPI(
    title="Ditto Studio",
    description="A local-first platform for managing and running Agent Packages.",
    version="0.1.0",
)


@app.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    """Return a lightweight status response for local health checks."""
    return {"status": "ok"}
