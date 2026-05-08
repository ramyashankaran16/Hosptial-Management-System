from fastapi import APIRouter, UploadFile, File
from fastapi.responses import FileResponse
import os, shutil

router = APIRouter(prefix="/files")

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload")
def upload(file: UploadFile = File(...)):
    path = f"{UPLOAD_DIR}/{file.filename}"
    with open(path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"filename": file.filename}

@router.get("/download/{filename}")
def download(filename: str):
    return FileResponse(f"{UPLOAD_DIR}/{filename}")