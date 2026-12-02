import os
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

app = FastAPI(title="SafeX API")

BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "index.html"

OWNER_SECURITY_CODE = "82949386037858894813"


class LookupRequest(BaseModel):
    query: str
    lookup_type: Optional[str] = "mobile"


class OwnerLoginRequest(BaseModel):
    code: str


@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    if INDEX_FILE.exists():
        return INDEX_FILE.read_text(encoding="utf-8")
    return HTMLResponse(
        content="<h1>SafeX API Running</h1>",
        status_code=200,
    )


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "safexapi"}


@app.post("/owner-login")
async def owner_login(payload: OwnerLoginRequest):
    if payload.code.strip() == OWNER_SECURITY_CODE:
        return {"success": True, "message": "Access Granted"}
    return JSONResponse(
        status_code=401,
        content={"success": False, "message": "Invalid Owner Code!"},
    )


@app.post("/api/lookup")
async def lookup_endpoint(payload: LookupRequest):
    return {
        "success": True,
        "type": payload.lookup_type,
        "query": payload.query,
        "message": "Endpoint ready. Connect lookup logic.",
    }


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": str(exc)},
    )


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8080))
    uvicorn.run("main:app", host="0.0.0.0", port=port)
    
