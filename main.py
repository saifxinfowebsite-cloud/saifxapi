import io
import os
import shutil
import uuid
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

UPLOAD_DIR = "uploads"
CHUNK_DIR = "chunks"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(CHUNK_DIR, exist_ok=True)


def _find_index_html() -> str | None:
    for path in ("index.html", "templates/index.html", "static/index.html"):
        if os.path.exists(path):
            return path
    return None


@app.get("/", response_class=HTMLResponse)
async def read_root():
    index_path = _find_index_html()
    if index_path:
        return FileResponse(index_path)
    raise HTTPException(status_code=404, detail="index.html not found.")


@app.post("/upload-chunk")
@app.post("/api/upload-chunk")
@app.post("/upload/chunk")
async def upload_chunk(
    file: UploadFile = File(...),
    chunk_index: int = Form(0),
    total_chunks: int = Form(1),
    upload_id: str = Form(default=""),
    filename: str = Form(default=""),
    dataset_name: str = Form(default=""),
    password: str | None = Form(default=None),
):
    if not file:
        raise HTTPException(status_code=400, detail="Chunk file missing.")

    session_id = upload_id.strip() or uuid.uuid4().hex
    safe_name = os.path.basename(filename or file.filename or f"{session_id}.zip")
    session_folder = os.path.join(CHUNK_DIR, session_id)
    os.makedirs(session_folder, exist_ok=True)

    chunk_path = os.path.join(session_folder, f"chunk_{chunk_index:06d}")
    data = await file.read()
    with open(chunk_path, "wb") as f:
        f.write(data)

    received_chunks = sorted(os.listdir(session_folder))
    is_complete = len(received_chunks) >= total_chunks

    final_path = None
    if is_complete:
        final_name = f"{dataset_name.strip()}_{safe_name}" if dataset_name.strip() else safe_name
        final_path = os.path.join(UPLOAD_DIR, final_name)
        with open(final_path, "wb") as outfile:
            for part in received_chunks:
                with open(os.path.join(session_folder, part), "rb") as infile:
                    outfile.write(infile.read())
        shutil.rmtree(session_folder, ignore_errors=True)

    return {
        "status": "completed" if is_complete else "chunk_received",
        "upload_id": session_id,
        "chunk_index": chunk_index,
        "total_chunks": total_chunks,
        "completed": is_complete,
        "filename": safe_name,
        "saved_path": final_path,
    }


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
        
