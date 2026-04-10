import json
import logging
from pathlib import Path

import anthropic

from backend.app.config import settings
from backend.app.services.vector_store import query_similar, get_all_documents

log = logging.getLogger(__name__)

_analysis_cache: dict[str, dict] = {}


def _cache_path(project_name: str) -> Path:
    safe = project_name.lower().replace(" ", "_").replace("-", "_")
    safe = "".join(c for c in safe if c.isalnum() or c == "_") or "unknown"
    return Path(settings.analysis_cache_dir) / f"{safe}.json"


def _load_from_disk(project_name: str) -> dict | None:
    path = _cache_path(project_name)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        log.warning("Failed to load cached analysis for %s: %s", project_name, exc)
        return None


def _save_to_disk(project_name: str, analysis: dict) -> None:
    path = _cache_path(project_name)
    try:
        path.write_text(json.dumps(analysis, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as exc:
        log.warning("Failed to save analysis cache for %s: %s", project_name, exc)


def delete_cached_analysis(project_name: str) -> None:
    _analysis_cache.pop(project_name, None)
    path = _cache_path(project_name)
    path.unlink(missing_ok=True)


def _get_claude_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


def _parse_json_response(response_text: str) -> dict:
    json_match = response_text
    if "```json" in response_text:
        json_match = response_text.split("```json")[1].split("```")[0]
    elif "```" in response_text:
        json_match = response_text.split("```")[1].split("```")[0]

    try:
        return json.loads(json_match.strip())
    except json.JSONDecodeError:
        return {
            "naming_conventions": [],
            "method_patterns": [],
            "folder_structure": {},
            "style_guide_summary": response_text,
        }


ANALYSIS_PROMPT = """You are an expert code analyst. I will provide you with code samples from an automation testing framework. Your job is to analyze the code and extract:

1. **Naming Conventions**: How are files, classes, methods, variables, and test cases named? (e.g., PascalCase for classes, snake_case for methods, camelCase for variables, specific prefixes/suffixes like "test_", "Test", "_spec", etc.)

2. **Method Patterns**: What common patterns are used? (e.g., Page Object Model, setup/teardown patterns, assertion styles, wait strategies, common utility methods, base classes, decorators/annotations)

3. **Folder Structure**: How are files organized? What goes where? (e.g., tests in /tests, page objects in /pages, utilities in /utils, configs in /config)

Analyze ALL the code samples below and return a JSON response with this exact structure:
```json
{{
    "naming_conventions": [
        {{
            "category": "class_naming",
            "pattern": "PascalCase with 'Page' suffix for page objects",
            "examples": ["LoginPage", "DashboardPage"],
            "description": "All page object classes use PascalCase and end with 'Page'"
        }}
    ],
    "method_patterns": [
        {{
            "category": "page_object_pattern",
            "pattern": "Page Object Model with base class",
            "examples": ["class LoginPage(BasePage)"],
            "description": "All page objects inherit from BasePage which provides common methods"
        }}
    ],
    "folder_structure": {{
        "description": "How the project is organized",
        "directories": {{
            "tests/": "Test files organized by feature",
            "pages/": "Page Object classes"
        }},
        "file_placement_rules": [
            "Test files go in tests/ with test_ prefix",
            "Page objects go in pages/ with _page.py suffix"
        ]
    }},
    "style_guide_summary": "A 2-3 paragraph summary of the overall coding style and conventions"
}}
```

Here are the code samples:

{code_samples}
"""


def analyze_project(project_name: str, force_refresh: bool = False) -> dict:
    if not force_refresh:
        if project_name in _analysis_cache:
            return _analysis_cache[project_name]
        disk_result = _load_from_disk(project_name)
        if disk_result is not None:
            _analysis_cache[project_name] = disk_result
            return disk_result

    all_docs = get_all_documents(project_name)
    if not all_docs:
        return {
            "naming_conventions": [],
            "method_patterns": [],
            "folder_structure": {},
            "style_guide_summary": "No code found to analyze.",
        }

    code_samples = []
    for doc in all_docs[:50]:
        file_path = doc["metadata"].get("file_path", "unknown")
        doc_type = doc["metadata"].get("type", "code")
        code_samples.append(f"--- File: {file_path} (type: {doc_type}) ---\n{doc['content']}")

    samples_text = "\n\n".join(code_samples)

    if len(samples_text) > 80000:
        samples_text = samples_text[:80000] + "\n\n[... truncated for length ...]"

    if not settings.anthropic_api_key or settings.anthropic_api_key == "your-api-key-here":
        raise ValueError(
            "Anthropic API key is not configured. "
            "Set ANTHROPIC_API_KEY in backend/.env before running analysis."
        )

    client = _get_claude_client()

    try:
        response = client.messages.create(
            model=settings.claude_model,
            max_tokens=4096,
            messages=[
                {
                    "role": "user",
                    "content": ANALYSIS_PROMPT.format(code_samples=samples_text),
                }
            ],
        )
    except anthropic.AuthenticationError:
        raise ValueError("Invalid Anthropic API key. Check ANTHROPIC_API_KEY in backend/.env.")
    except anthropic.APIError as exc:
        raise RuntimeError(f"Claude API error during analysis: {exc}")

    response_text = response.content[0].text

    analysis = _parse_json_response(response_text)

    _analysis_cache[project_name] = analysis
    _save_to_disk(project_name, analysis)
    return analysis


def get_cached_analysis(project_name: str) -> dict | None:
    if project_name in _analysis_cache:
        return _analysis_cache[project_name]
    disk_result = _load_from_disk(project_name)
    if disk_result is not None:
        _analysis_cache[project_name] = disk_result
    return disk_result
