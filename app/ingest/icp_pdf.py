from __future__ import annotations
import io
import re
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False

try:
    import PyPDF2
    HAS_PYPDF2 = True
except ImportError:
    HAS_PYPDF2 = False


@dataclass
class ParsedICP:
    raw_text: str = ""
    company_name: str = ""
    target_role: str = ""
    pain_points: list[str] = field(default_factory=list)
    value_props: list[str] = field(default_factory=list)
    qual_questions: list[str] = field(default_factory=list)
    services_offered: str = ""
    goal: str = ""


def extract_text_from_pdf(path: str | Path) -> str:
    path = Path(path)
    text = ""
    if HAS_PDFPLUMBER:
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                t = page.extract_text() or ""
                text += t + "\n"
    elif HAS_PYPDF2:
        with open(path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += (page.extract_text() or "") + "\n"
    return text.strip()


def parse_icp(text: str) -> ParsedICP:
    """
    Heuristic parser for ICP PDFs.
    Looks for section headers and extracts structured data.
    """
    parsed = ParsedICP(raw_text=text)

    # Company name
    m = re.search(r"(?:company|client|firm)[:\s]+([A-Z][A-Za-z0-9 &\.]+)", text, re.I)
    if m:
        parsed.company_name = m.group(1).strip()

    # Services offered
    m = re.search(r"(?:services?|offerings?|products?)[:\s\n]+(.+?)(?:\n\n|\Z)", text, re.I | re.DOTALL)
    if m:
        parsed.services_offered = m.group(1).strip()[:400]

    # Goal
    m = re.search(r"(?:goal|objective|purpose)[:\s\n]+(.+?)(?:\n\n|\Z)", text, re.I | re.DOTALL)
    if m:
        parsed.goal = m.group(1).strip()[:200]

    # Pain points (bullet-listed)
    pain_section = re.search(r"(?:pain\s+points?|challenges?)[:\s\n]+(.+?)(?:\n\n|\Z)", text, re.I | re.DOTALL)
    if pain_section:
        bullets = re.findall(r"[-•*]\s*(.+)", pain_section.group(1))
        parsed.pain_points = [b.strip() for b in bullets[:5]]

    # Qualification questions
    qual_section = re.search(r"(?:qualification\s+questions?|qual\s+questions?)[:\s\n]+(.+?)(?:\n\n|\Z)", text, re.I | re.DOTALL)
    if qual_section:
        bullets = re.findall(r"[-•*\d\.]\s*(.+\?)", qual_section.group(1))
        parsed.qual_questions = [b.strip() for b in bullets[:5]]

    return parsed
