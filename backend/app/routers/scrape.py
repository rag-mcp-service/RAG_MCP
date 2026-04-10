import logging

from fastapi import APIRouter, HTTPException

from backend.app.models.schemas import (
    ScrapeRequest,
    ScrapeResponse,
    DetectUrlsRequest,
    DetectUrlsResponse,
    DetectLoginResponse,
)
from backend.app.services.scraper import scrape_page, detect_urls_from_code, detect_login_info_from_code
from backend.app.services.vector_store import get_all_documents, get_collection_count

log = logging.getLogger(__name__)

router = APIRouter(prefix="/scrape", tags=["Scraper"])


@router.post("/extract", response_model=ScrapeResponse)
async def extract_locators(request: ScrapeRequest):
    """Scrape a live URL and return element locators (with optional login)."""
    if not request.url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="URL must start with http:// or https://")

    try:
        result = await scrape_page(
            url=request.url,
            login_url=request.login_url or None,
            login_username=request.login_username or None,
            login_password=request.login_password or None,
            username_selector=request.username_selector or None,
            password_selector=request.password_selector or None,
            submit_selector=request.submit_selector or None,
        )
    except Exception as exc:
        log.exception("Scraping failed for %s", request.url)
        raise HTTPException(status_code=500, detail=f"Scraping failed: {exc}")

    return ScrapeResponse(**result)


@router.post("/from-project", response_model=DetectUrlsResponse)
async def detect_urls(request: DetectUrlsRequest):
    """Scan ingested framework code and return detected URLs."""
    count = get_collection_count(request.project_name)
    if count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Project '{request.project_name}' has not been ingested yet.",
        )

    docs = get_all_documents(request.project_name)
    urls = detect_urls_from_code(docs)

    return DetectUrlsResponse(
        project_name=request.project_name,
        urls=urls,
    )


@router.post("/detect-login", response_model=DetectLoginResponse)
async def detect_login(request: DetectUrlsRequest):
    """Auto-detect login credentials and selectors from ingested framework code."""
    count = get_collection_count(request.project_name)
    if count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Project '{request.project_name}' has not been ingested yet.",
        )

    docs = get_all_documents(request.project_name)
    info = detect_login_info_from_code(docs)

    return DetectLoginResponse(project_name=request.project_name, **info)
