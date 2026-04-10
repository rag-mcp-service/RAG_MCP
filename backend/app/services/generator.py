import json
import logging
import time

import anthropic

from backend.app.config import settings
from backend.app.services.vector_store import query_similar
from backend.app.services.analyzer import get_cached_analysis, analyze_project

log = logging.getLogger(__name__)


def _get_claude_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


GENERATION_PROMPT = """You are an expert test automation engineer. Your task is to generate test automation code based on a natural language test case description.

You MUST follow the exact conventions, patterns, and structure of the existing automation framework provided below. Do NOT invent your own patterns - match what already exists.

## Framework Conventions & Style Guide
{conventions}

## Relevant Code from the Framework (for reference)
{relevant_code}

## Test Case Description
{test_description}

{additional_context}

{locators_section}

## Instructions
1. Generate the test code that implements the described test case
2. Use EXACTLY the same naming conventions (class names, method names, file names) as the existing framework
3. Use the same base classes, imports, and patterns visible in the reference code
4. Determine the correct file path where this test should be placed based on the folder structure
5. If the test requires new page objects or helper methods, generate those too
6. If real page locators are provided above, you MUST use them instead of inventing locator values.
   - Each element has a "RECOMMENDED LOCATOR" — use that exact selector in the generated code.
   - Locator priority (use the highest available): data-testid > id > name > className > CSS selector > XPath.
   - NEVER fall back to XPath when a higher-priority locator is available for an element.
   - The recommended locator is already a usable CSS/XPath selector string — copy it directly into the code

Return your response as JSON with this exact structure:
```json
{{
    "generated_files": [
        {{
            "file_path": "tests/test_login.py",
            "content": "the full file content here",
            "explanation": "Why this file is needed and where it goes"
        }}
    ],
    "conventions_applied": [
        "Used snake_case for test method names",
        "Inherited from BaseTest class",
        "Placed in tests/authentication/ directory"
    ],
    "reasoning": "Explanation of design decisions and how the test maps to the framework patterns"
}}
```

Generate COMPLETE, RUNNABLE code. Do not use placeholders or TODO comments.
"""


_STRATEGY_LABELS = {
    "data_testid": "data-testid",
    "id": "id",
    "name": "name",
    "class_name": "className",
    "tag_name": "tagName",
    "css": "CSS selector",
    "xpath": "XPath",
}


def _format_locators_section(locators: list[dict] | None, page_url: str = "") -> str:
    if not locators:
        return ""
    lines = [
        "## Real Page Locators (scraped from the live page)",
        f"Page URL: {page_url}" if page_url else "",
        "",
        "IMPORTANT: Use these REAL locators in the generated code.",
        "Priority order: data-testid > id > name > className > CSS > XPath.",
        "Each element shows a RECOMMENDED LOCATOR — use it directly.",
        "DO NOT use XPath if a higher-priority locator exists for that element.",
        "",
    ]
    for i, el in enumerate(locators, 1):
        tag = el.get("tag", "?")
        text = el.get("text", "")
        best = el.get("best_locator", "")
        strategy = el.get("best_strategy", "")
        locs = el.get("locators", {})

        label = _STRATEGY_LABELS.get(strategy, strategy)
        lines.append(f"### Element {i}: <{tag}> {text}")
        lines.append(f"  >>> RECOMMENDED LOCATOR ({label}): {best}")

        for k, v in locs.items():
            if k == strategy:
                continue
            k_label = _STRATEGY_LABELS.get(k, k)
            lines.append(f"  alt ({k_label}): {v}")
        lines.append("")

    return "\n".join(lines)


def generate_test(
    project_name: str,
    test_description: str,
    additional_context: str = "",
    page_url: str = "",
    locators: list[dict] | None = None,
) -> dict:
    analysis = get_cached_analysis(project_name)
    if analysis is None:
        analysis = analyze_project(project_name)

    conventions_text = json.dumps(analysis, indent=2)

    relevant_docs = query_similar(project_name, test_description, top_k=settings.top_k_retrieval)

    code_context_parts = []
    for doc in relevant_docs:
        file_path = doc["metadata"].get("file_path", "unknown")
        similarity = doc.get("similarity", 0)
        code_context_parts.append(
            f"--- File: {file_path} (relevance: {similarity:.2f}) ---\n{doc['content']}"
        )

    relevant_code_text = "\n\n".join(code_context_parts)

    additional_section = ""
    if additional_context:
        additional_section = f"## Additional Context\n{additional_context}"

    locators_section = _format_locators_section(locators, page_url)

    prompt = GENERATION_PROMPT.format(
        conventions=conventions_text,
        relevant_code=relevant_code_text,
        test_description=test_description,
        additional_context=additional_section,
        locators_section=locators_section,
    )

    if not settings.anthropic_api_key or settings.anthropic_api_key == "your-api-key-here":
        raise ValueError(
            "Anthropic API key is not configured. "
            "Set ANTHROPIC_API_KEY in backend/.env before generating tests."
        )

    client = _get_claude_client()

    max_retries = 4
    base_delay = 3
    response = None

    for attempt in range(1, max_retries + 1):
        try:
            response = client.messages.create(
                model=settings.claude_model,
                max_tokens=8192,
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
            )
            break
        except anthropic.AuthenticationError:
            raise ValueError("Invalid Anthropic API key. Check ANTHROPIC_API_KEY in backend/.env.")
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as exc:
            status = getattr(exc, "status_code", None)
            is_retryable = status in (429, 529, 500, 502, 503) or isinstance(exc, anthropic.APIConnectionError)
            if is_retryable and attempt < max_retries:
                delay = base_delay * (2 ** (attempt - 1))
                log.warning(
                    "Claude API attempt %d/%d failed (status=%s), retrying in %ds...",
                    attempt, max_retries, status, delay,
                )
                time.sleep(delay)
            else:
                raise RuntimeError(f"Claude API error after {attempt} attempt(s): {exc}")
        except anthropic.APIError as exc:
            raise RuntimeError(f"Claude API error during generation: {exc}")

    if response is None:
        raise RuntimeError("Claude API did not return a response after retries.")

    response_text = response.content[0].text

    json_text = response_text
    if "```json" in response_text:
        json_text = response_text.split("```json")[1].split("```")[0]
    elif "```" in response_text:
        json_text = response_text.split("```")[1].split("```")[0]

    try:
        result = json.loads(json_text.strip())
    except json.JSONDecodeError:
        log.warning("Failed to parse Claude response as JSON for project=%s", project_name)
        result = {
            "generated_files": [
                {
                    "file_path": "generated_test.py",
                    "content": response_text,
                    "explanation": "Could not parse structured response; raw output provided.",
                }
            ],
            "conventions_applied": [],
            "reasoning": "Response could not be parsed as JSON.",
        }

    return result
