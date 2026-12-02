from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3, os

app = FastAPI(title="SafeX API")
DB_FILE = "database.db"

# ओनर लॉगिन के लिए आपका 20-अंकों का सीक्रेट कोड
OWNER_CODE = "82949386037858894813"


class OwnerLoginRequest(BaseModel):
    code: str


def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS keys
                 (key TEXT PRIMARY KEY, owner TEXT, channels TEXT, expiry TEXT)""")
    conn.commit()
    conn.close()


init_db()


@app.get("/")
def home():
    return {"status": "SafeX API is running"}


@app.post("/owner-login")
def owner_login(data: OwnerLoginRequest):
    if data.code == OWNER_CODE:
        return {
            "success": True,
            "role": "owner",
            "message": "Owner access granted",
        }
    raise HTTPException(status_code=401, detail="Invalid owner code")
  
