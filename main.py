from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import zipfile
import io
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Zip Inspector API"}

@app.post("/inspect-zip")
async def inspect_zip(
    file: UploadFile = File(...),
    password: str = Form(None)
):
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a ZIP file.")
    
    try:
        contents = await file.read()
        zip_buffer = io.BytesIO(contents)
        
        with zipfile.ZipFile(zip_buffer) as zf:
            if password:
                zf.setpassword(password.encode('utf-8'))
            
            file_list = []
            for member in zf.infolist():
                try:
                    is_encrypted = member.flag_bits & 0x1
                    if is_encrypted and not password:
                        status = "Encrypted (Password Required)"
                    else:
                        zf.read(member.filename)
                        status = "Accessible"
                except RuntimeError:
                    status = "Encrypted (Wrong Password)"
                except Exception as e:
                    status = f"Error: {str(e)}"
                
                file_list.append({
                    "filename": member.filename,
                    "file_size": member.file_size,
                    "status": status
                })
                
        return {"filename": file.filename, "files": file_list}
        
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Corrupted ZIP file.")
    except RuntimeError as e:
        if "Bad password" in str(e):
            raise HTTPException(status_code=400, detail="Incorrect password.")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")
        
