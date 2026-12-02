import io
import zipfile
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/inspect-zip")
async def inspect_zip(
    zip_password: Optional[str] = Form(None),
    file: UploadFile = File(...)
):
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip files are supported.")
    
    zip_bytes = await file.read()
    password_bytes = zip_password.encode('utf-8') if zip_password else None
    
    file_info = []
    
    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes), 'r') as zf:
            for member in zf.infolist():
                if member.is_dir() or member.filename.startswith('__MACOSX'):
                    continue
                file_info.append({
                    "filename": member.filename,
                    "size_bytes": member.file_size,
                    "compressed_size": member.compress_size
                })
                
            if not file_info:
                raise HTTPException(status_code=400, detail="No valid files found in ZIP.")
                    
    except RuntimeError as e:
        if "password" in str(e).lower():
            raise HTTPException(status_code=401, detail="Incorrect ZIP password.")
        raise HTTPException(status_code=400, detail="Archive error.")
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Corrupted ZIP file.")

    return {
        "status": "inspection_success",
        "files": file_info
    }
    
