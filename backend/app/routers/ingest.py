import os
import zipfile
import tempfile
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from backend.app.config import settings
from backend.app.models.schemas import IngestResponse
from backend.app.services.chunker import process_directory
from backend.app.services.vector_store import store_chunks, get_collection_count

router = APIRouter(prefix="/ingest", tags=["Ingestion"])


@router.post("/upload", response_model=IngestResponse)
async def upload_framework(
    project_name: str = Form(...),
    description: str = Form(""),
    files: list[UploadFile] = File(...),
):
    """Upload framework code and documentation files. Accepts a ZIP or individual files."""
    project_dir = Path(settings.upload_dir) / project_name
    os.makedirs(project_dir, exist_ok=True)

    uploaded_count = 0

    for upload_file in files:
        if upload_file.filename is None:
            continue

        file_content = await upload_file.read()

        if upload_file.filename.endswith(".zip"):
            with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
                tmp.write(file_content)
                tmp_path = tmp.name

            try:
                with zipfile.ZipFile(tmp_path, "r") as zf:
                    zf.extractall(project_dir)
                    uploaded_count += len(zf.namelist())
            finally:
                os.unlink(tmp_path)
        else:
            relative_path = upload_file.filename.replace("\\", "/")
            file_dest = project_dir / relative_path
            os.makedirs(file_dest.parent, exist_ok=True)
            file_dest.write_bytes(file_content)
            uploaded_count += 1

    chunks, processed_files = process_directory(
        project_dir,
        chunk_size=settings.chunk_size,
        overlap=settings.chunk_overlap,
    )

    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="No processable code or documentation files found in the upload.",
        )

    total_stored = store_chunks(project_name, chunks)

    return IngestResponse(
        project_name=project_name,
        total_chunks=total_stored,
        file_count=len(processed_files),
        message=f"Successfully ingested {len(processed_files)} files into {total_stored} chunks.",
    )


@router.post("/from-path", response_model=IngestResponse)
async def ingest_from_local_path(
    project_name: str = Form(...),
    directory_path: str = Form(...),
    description: str = Form(""),
):
    """Ingest framework from a local directory path on the server."""
    source_dir = Path(directory_path)
    if not source_dir.exists() or not source_dir.is_dir():
        raise HTTPException(status_code=400, detail=f"Directory not found: {directory_path}")

    chunks, processed_files = process_directory(
        source_dir,
        chunk_size=settings.chunk_size,
        overlap=settings.chunk_overlap,
    )

    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="No processable code or documentation files found in the directory.",
        )

    total_stored = store_chunks(project_name, chunks)

    return IngestResponse(
        project_name=project_name,
        total_chunks=total_stored,
        file_count=len(processed_files),
        message=f"Successfully ingested {len(processed_files)} files into {total_stored} chunks.",
    )


@router.get("/status/{project_name}")
async def get_ingest_status(project_name: str):
    count = get_collection_count(project_name)
    project_dir = Path(settings.upload_dir) / project_name
    has_files = project_dir.exists() and any(project_dir.rglob("*"))

    return {
        "project_name": project_name,
        "chunk_count": count,
        "has_uploaded_files": has_files,
        "is_ingested": count > 0,
    }
