from pydantic import BaseModel


class IngestRequest(BaseModel):
    project_name: str
    description: str = ""


class IngestResponse(BaseModel):
    project_name: str
    total_chunks: int
    file_count: int
    message: str


class AnalyzeRequest(BaseModel):
    project_name: str


class Convention(BaseModel):
    category: str
    pattern: str
    examples: list[str]
    description: str


class AnalyzeResponse(BaseModel):
    project_name: str
    naming_conventions: list[Convention]
    method_patterns: list[Convention]
    folder_structure: dict
    style_guide_summary: str


class GenerateRequest(BaseModel):
    project_name: str
    test_description: str
    additional_context: str = ""
    page_url: str = ""
    login_url: str = ""
    login_username: str = ""
    login_password: str = ""
    username_selector: str = ""
    password_selector: str = ""
    submit_selector: str = ""
    locators: list[dict] | None = None


class GeneratedFile(BaseModel):
    file_path: str
    content: str
    explanation: str


class GenerateResponse(BaseModel):
    test_description: str
    generated_files: list[GeneratedFile]
    conventions_applied: list[str]
    reasoning: str


class ProjectInfo(BaseModel):
    name: str
    description: str
    file_count: int
    chunk_count: int
    has_analysis: bool


# --- Scraper models ---

class ScrapeRequest(BaseModel):
    url: str
    login_url: str = ""
    login_username: str = ""
    login_password: str = ""
    username_selector: str = ""
    password_selector: str = ""
    submit_selector: str = ""


class ScrapedElement(BaseModel):
    tag: str
    text: str
    element_type: str
    role: str
    locators: dict[str, str]
    best_locator: str
    best_strategy: str


class ScrapeResponse(BaseModel):
    url: str
    page_title: str
    element_count: int
    elements: list[ScrapedElement]


class DetectUrlsRequest(BaseModel):
    project_name: str


class DetectUrlsResponse(BaseModel):
    project_name: str
    urls: list[str]


class DetectLoginResponse(BaseModel):
    project_name: str
    login_url: str
    login_username: str
    login_password: str
    username_selector: str
    password_selector: str
    submit_selector: str
    detected: bool
