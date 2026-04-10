import logging

from fastapi import APIRouter, HTTPException

from backend.app.models.schemas import GenerateRequest, GenerateResponse, GeneratedFile
from backend.app.services.generator import generate_test
from backend.app.services.scraper import scrape_page
from backend.app.services.vector_store import get_collection_count

log = logging.getLogger(__name__)

router = APIRouter(prefix="/generate", tags=["Generation"])


@router.post("/", response_model=GenerateResponse)
async def generate_test_code(request: GenerateRequest):
    """Generate test automation code from a natural language description.

    If page_url is provided and no pre-scraped locators are given, the
    server will automatically scrape the page for real element locators
    before generating the test code.
    """
    count = get_collection_count(request.project_name)
    if count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Project '{request.project_name}' has not been ingested yet. Please ingest the framework first.",
        )

    locators = request.locators

    if request.page_url and not locators:
        try:
            scrape_result = await scrape_page(
                url=request.page_url,
                login_url=request.login_url or None,
                login_username=request.login_username or None,
                login_password=request.login_password or None,
                username_selector=request.username_selector or None,
                password_selector=request.password_selector or None,
                submit_selector=request.submit_selector or None,
            )
            locators = scrape_result.get("elements")
            log.info(
                "Auto-scraped %d elements from %s",
                len(locators or []),
                request.page_url,
            )
        except Exception:
            log.exception("Auto-scrape failed for %s, generating without locators", request.page_url)

    try:
        result = generate_test(
            project_name=request.project_name,
            test_description=request.test_description,
            additional_context=request.additional_context,
            page_url=request.page_url,
            locators=locators,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    generated_files = [GeneratedFile(**f) for f in result.get("generated_files", [])]

    return GenerateResponse(
        test_description=request.test_description,
        generated_files=generated_files,
        conventions_applied=result.get("conventions_applied", []),
        reasoning=result.get("reasoning", ""),
    )
