import io
import os
import zipfile
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=HTMLResponse)
async def read_root():
    for path in ("index.html", "templates/index.html", "static/index.html"):
        if os.path.exists(path):
            return FileResponse(path)
    raise HTTPException(status_code=404, detail="index.html not found.")


@app.post("/inspect-zip")
async def inspect_zip(
    file: UploadFile = File(...),
    password: str | None = Form(None),
):
    if not file.filename or not file.filename.endswith(".zip"):
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Please upload a ZIP file.",
        )

    try:
        contents = await file.read()
        zip_buffer = io.BytesIO(contents)

        with zipfile.ZipFile(zip_buffer) as zf:
            if password:
                zf.setpassword(password.encode("utf-8"))

            file_list = []
            for member in zf.infolist():
                if member.is_dir():
                    continue

                is_encrypted = bool(member.flag_bits & 0x1)
                try:
                    if is_encrypted and not password:
                        status = "Encrypted (Password Required)"
                    else:
                        zf.read(member.filename)
                        status = "Accessible"
                except RuntimeError:
                    status = "Encrypted (Wrong Password)"
                except Exception as exc:
                    status = f"Error: {str(exc)}"

                file_list.append({
                    "filename": member.filename,
                    "file_size": member.file_size,
                    "compressed_size": member.compress_size,
                    "is_encrypted": is_encrypted,
                    "status": status,
                })

        return {
            "filename": file.filename,
            "total_files": len(file_list),
            "files": file_list,
        }

    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Corrupted ZIP file.")
    except RuntimeError as exc:
        if "Bad password" in str(exc):
            raise HTTPException(status_code=400, detail="Incorrect password.")
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Internal Server Error: {str(exc)}"
        )
        
