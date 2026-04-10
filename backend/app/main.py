import shutil
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import settings
from backend.app.routers import ingest, analyze, generate, scrape
from backend.app.services.vector_store import list_projects, get_collection_count, delete_project
from backend.app.services.analyzer import delete_cached_analysis

app = FastAPI(
    title="RAG Test Automation Assistant",
    description="A RAG system that learns your automation framework's conventions and generates test code.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingest.router, prefix="/api")
app.include_router(analyze.router, prefix="/api")
app.include_router(generate.router, prefix="/api")
app.include_router(scrape.router, prefix="/api")


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "RAG Test Automation Assistant is running"}


@app.get("/api/projects")
async def list_all_projects():
    projects = list_projects()
    return {
        "projects": [
            {"name": p, "chunk_count": get_collection_count(p)}
            for p in projects
        ]
    }


@app.delete("/api/projects/{project_name}")
async def remove_project(project_name: str):
    deleted = delete_project(project_name)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Project '{project_name}' not found.")

    delete_cached_analysis(project_name)

    upload_dir = Path(settings.upload_dir) / project_name
    if upload_dir.exists():
        shutil.rmtree(upload_dir, ignore_errors=True)

    return {"message": f"Project '{project_name}' deleted successfully."}
