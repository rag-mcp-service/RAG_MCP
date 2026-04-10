import re
from pathlib import Path

import chardet

CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cs", ".rb", ".go",
    ".kt", ".swift", ".php", ".scala", ".rs", ".cpp", ".c", ".h",
    ".robot", ".feature",
}

DOC_EXTENSIONS = {
    ".md", ".txt", ".rst", ".html", ".htm", ".adoc", ".wiki",
}

IGNORE_DIRS = {
    "node_modules", ".git", "__pycache__", ".venv", "venv", "env",
    ".idea", ".vscode", "dist", "build", ".tox", ".pytest_cache",
    "bin", "obj", ".gradle",
}

IGNORE_FILES = {
    ".DS_Store", "Thumbs.db", ".gitignore", "package-lock.json",
    "yarn.lock", "poetry.lock",
}


def _detect_encoding(file_path: Path) -> str:
    raw = file_path.read_bytes()
    detected = chardet.detect(raw)
    return detected.get("encoding") or "utf-8"


def _read_file_safe(file_path: Path) -> str | None:
    try:
        encoding = _detect_encoding(file_path)
        return file_path.read_text(encoding=encoding, errors="replace")
    except Exception:
        return None


def _is_code_file(path: Path) -> bool:
    return path.suffix.lower() in CODE_EXTENSIONS


def _is_doc_file(path: Path) -> bool:
    return path.suffix.lower() in DOC_EXTENSIONS


def _should_skip(path: Path) -> bool:
    parts = path.parts
    return any(part in IGNORE_DIRS for part in parts) or path.name in IGNORE_FILES


def chunk_code(content: str, file_path: str, chunk_size: int = 1500, overlap: int = 200) -> list[dict]:
    """Split code into chunks at logical boundaries (class/function definitions)."""
    lines = content.split("\n")
    chunks = []
    current_chunk_lines: list[str] = []
    current_size = 0

    boundary_patterns = [
        re.compile(r"^\s*(class |def |function |const |let |var |export |public |private |protected |async |describe\(|it\(|test\(|@Test)"),
        re.compile(r"^\s*(import |from |require\(|using |package )"),
    ]

    def is_boundary(line: str) -> bool:
        return any(p.match(line) for p in boundary_patterns)

    for i, line in enumerate(lines):
        line_size = len(line) + 1

        if current_size + line_size > chunk_size and current_chunk_lines:
            chunk_text = "\n".join(current_chunk_lines)
            chunks.append({
                "content": chunk_text,
                "metadata": {
                    "file_path": file_path,
                    "type": "code",
                    "language": Path(file_path).suffix.lstrip("."),
                    "start_line": i - len(current_chunk_lines) + 1,
                    "end_line": i,
                },
            })

            overlap_lines = []
            overlap_size = 0
            for prev_line in reversed(current_chunk_lines):
                if overlap_size + len(prev_line) > overlap:
                    break
                overlap_lines.insert(0, prev_line)
                overlap_size += len(prev_line) + 1

            current_chunk_lines = overlap_lines
            current_size = overlap_size

        elif is_boundary(line) and current_size > chunk_size * 0.6 and current_chunk_lines:
            chunk_text = "\n".join(current_chunk_lines)
            chunks.append({
                "content": chunk_text,
                "metadata": {
                    "file_path": file_path,
                    "type": "code",
                    "language": Path(file_path).suffix.lstrip("."),
                    "start_line": i - len(current_chunk_lines) + 1,
                    "end_line": i,
                },
            })
            current_chunk_lines = []
            current_size = 0

        current_chunk_lines.append(line)
        current_size += line_size

    if current_chunk_lines:
        chunk_text = "\n".join(current_chunk_lines)
        chunks.append({
            "content": chunk_text,
            "metadata": {
                "file_path": file_path,
                "type": "code",
                "language": Path(file_path).suffix.lstrip("."),
                "start_line": len(lines) - len(current_chunk_lines) + 1,
                "end_line": len(lines),
            },
        })

    return chunks


def chunk_document(content: str, file_path: str, chunk_size: int = 1500, overlap: int = 200) -> list[dict]:
    """Split documentation into chunks at section boundaries."""
    sections = re.split(r"\n(?=#{1,4}\s|\n\n)", content)
    chunks = []
    current_text = ""

    for section in sections:
        if len(current_text) + len(section) > chunk_size and current_text:
            chunks.append({
                "content": current_text.strip(),
                "metadata": {
                    "file_path": file_path,
                    "type": "documentation",
                    "format": Path(file_path).suffix.lstrip("."),
                },
            })
            if overlap > 0:
                current_text = current_text[-overlap:] + section
            else:
                current_text = section
        else:
            current_text += "\n" + section if current_text else section

    if current_text.strip():
        chunks.append({
            "content": current_text.strip(),
            "metadata": {
                "file_path": file_path,
                "type": "documentation",
                "format": Path(file_path).suffix.lstrip("."),
            },
        })

    return chunks


def process_directory(directory: Path, chunk_size: int = 1500, overlap: int = 200) -> tuple[list[dict], list[str]]:
    """Walk a directory and produce chunks for all code and doc files."""
    all_chunks: list[dict] = []
    processed_files: list[str] = []

    for file_path in sorted(directory.rglob("*")):
        if not file_path.is_file():
            continue
        if _should_skip(file_path):
            continue

        relative_path = str(file_path.relative_to(directory))
        content = _read_file_safe(file_path)
        if content is None or len(content.strip()) == 0:
            continue

        if _is_code_file(file_path):
            chunks = chunk_code(content, relative_path, chunk_size, overlap)
        elif _is_doc_file(file_path):
            chunks = chunk_document(content, relative_path, chunk_size, overlap)
        else:
            continue

        all_chunks.extend(chunks)
        processed_files.append(relative_path)

    return all_chunks, processed_files
