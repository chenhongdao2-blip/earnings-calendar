"""
PDF text extraction and section-based chunking.

Shared by ingest_reports.py and index_hc_reports.py.
"""

import re
from pathlib import Path
from typing import List, Dict

import fitz  # pymupdf


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract text from PDF using pymupdf."""
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text
    except Exception as e:
        print(f"Error extracting {pdf_path.name}: {e}")
        return ""


def chunk_by_section(text: str, max_chunk_size: int = 2000) -> List[Dict[str, str]]:
    """
    Chunk text by section markers (Chinese and English patterns).

    Returns list of dicts with keys: text, section_title
    """
    section_pattern = r'(?:[一二三四五六七八九十]+、|[0-9]+\.|##+ |【.*?】)'
    sections = re.split(f'({section_pattern})', text)

    chunks = []
    current_section = "Introduction"
    current_content = ""

    for segment in sections:
        if re.match(section_pattern, segment.strip()):
            if current_content.strip():
                chunks.extend(_split_large_section(current_content, current_section, max_chunk_size))
            current_section = segment.strip()
            current_content = ""
        else:
            current_content += segment

    if current_content.strip():
        chunks.extend(_split_large_section(current_content, current_section, max_chunk_size))

    if not chunks:
        chunks = _chunk_by_size(text, max_chunk_size)

    return chunks


def _split_large_section(content: str, section_title: str, max_size: int) -> List[Dict[str, str]]:
    """Split large section into smaller chunks."""
    content = content.strip()
    if len(content) <= max_size:
        return [{"text": content, "section_title": section_title}]

    paragraphs = re.split(r'\n\s*\n|\n', content)
    chunks = []
    current_chunk = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(current_chunk) + len(para) + 1 <= max_size:
            current_chunk += para + "\n"
        else:
            if current_chunk:
                chunks.append({"text": current_chunk.strip(), "section_title": section_title})
            current_chunk = para + "\n"

    if current_chunk:
        chunks.append({"text": current_chunk.strip(), "section_title": section_title})

    return chunks


def _chunk_by_size(text: str, max_size: int) -> List[Dict[str, str]]:
    """Fallback: chunk by character size."""
    paragraphs = re.split(r'\n\s*\n|\n', text)
    chunks = []
    current_chunk = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(current_chunk) + len(para) + 1 <= max_size:
            current_chunk += para + "\n"
        else:
            if current_chunk:
                chunks.append({"text": current_chunk.strip(), "section_title": "Content"})
            current_chunk = para + "\n"

    if current_chunk:
        chunks.append({"text": current_chunk.strip(), "section_title": "Content"})

    return chunks
