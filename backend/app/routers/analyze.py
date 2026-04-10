from fastapi import APIRouter, HTTPException

from backend.app.models.schemas import AnalyzeRequest, AnalyzeResponse, Convention
from backend.app.services.analyzer import analyze_project, get_cached_analysis
from backend.app.services.vector_store import get_collection_count

router = APIRouter(prefix="/analyze", tags=["Analysis"])


@router.post("/", response_model=AnalyzeResponse)
async def analyze_framework(request: AnalyzeRequest):
    """Analyze the ingested framework to extract conventions and patterns."""
    count = get_collection_count(request.project_name)
    if count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Project '{request.project_name}' has not been ingested yet.",
        )

    try:
        analysis = analyze_project(request.project_name, force_refresh=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    naming = [Convention(**c) for c in analysis.get("naming_conventions", [])]
    methods = [Convention(**c) for c in analysis.get("method_patterns", [])]

    return AnalyzeResponse(
        project_name=request.project_name,
        naming_conventions=naming,
        method_patterns=methods,
        folder_structure=analysis.get("folder_structure", {}),
        style_guide_summary=analysis.get("style_guide_summary", ""),
    )


@router.get("/cached/{project_name}")
async def get_cached_analysis_endpoint(project_name: str):
    """Get the cached analysis without re-running (faster)."""
    analysis = get_cached_analysis(project_name)
    if analysis is None:
        raise HTTPException(
            status_code=404,
            detail="No cached analysis found. Run analysis first.",
        )
    return analysis
