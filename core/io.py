"""Resume + JD ingestion: PDF, DOCX, plain text, URL."""
from __future__ import annotations

import io
from pathlib import Path

import httpx
from bs4 import BeautifulSoup


def read_resume(path_or_text: str) -> str:
    """Auto-detect: file path (pdf/docx/txt/md) or raw text."""
    p = Path(path_or_text)
    if p.exists() and p.is_file():
        suffix = p.suffix.lower()
        if suffix == ".pdf":
            return _pdf_to_text(p)
        if suffix == ".docx":
            return _docx_to_text(p)
        return p.read_text(encoding="utf-8", errors="ignore")
    return path_or_text


def _pdf_to_text(path: Path) -> str:
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _docx_to_text(path: Path) -> str:
    from docx import Document
    doc = Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs)


async def fetch_jd(source: str) -> str:
    """JD source can be a URL or raw text."""
    if source.startswith(("http://", "https://")):
        async with httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; JobAgent/1.0)"},
        ) as client:
            r = await client.get(source)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            text = soup.get_text(separator="\n")
            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            return "\n".join(lines)
    return source
