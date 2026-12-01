"""
VENARIX AI - ATS-Friendly Resume Document Service

Generates DOCX and PDF from the same approved structured resume data.
Supports both legacy plain-text sections and the evidence-backed
employment_history, projects, and education records.
Original uploaded files are never stored; generated documents are bytes.
"""

from io import BytesIO
from typing import Any
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem,
)


def _content(value: Any) -> str:
    """Accept plain strings or EvidenceBackedText dictionaries/models."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        return str(value.get("content", "")).strip()
    model_dump = getattr(value, "model_dump", None)
    if callable(model_dump):
        return _content(model_dump())
    return str(value).strip()


def _records(resume_data: dict[str, Any], key: str) -> list[dict[str, Any]]:
    values = resume_data.get(key, []) or []
    if not isinstance(values, list):
        raise ValueError(f"{key} must be a list.")
    result = []
    for item in values:
        if hasattr(item, "model_dump"):
            item = item.model_dump()
        if not isinstance(item, dict):
            raise ValueError(f"Each {key} entry must be an object.")
        result.append(item)
    return result


def validate_resume_data(resume_data: dict[str, Any]) -> None:
    """Validate legacy and structured resume fields before rendering."""
    if not isinstance(resume_data, dict):
        raise ValueError("Resume data must be a dictionary.")
    if not _content(resume_data.get("name")):
        raise ValueError("Candidate name is required.")

    contact = resume_data.get("contact", []) or []
    if not isinstance(contact, list):
        raise ValueError("Contact information must be a list.")

    sections = resume_data.get("sections", []) or []
    if not isinstance(sections, list):
        raise ValueError("Resume sections must be a list.")
    if not sections and not any(resume_data.get(k) for k in ("employment_history", "projects", "education")):
        raise ValueError("At least one resume section or structured resume record is required.")

    for section in sections:
        if not isinstance(section, dict):
            if hasattr(section, "model_dump"):
                section = section.model_dump()
            else:
                raise ValueError("Each resume section must be an object.")
        if not _content(section.get("heading")):
            raise ValueError("Every resume section needs a heading.")
        for field in ("paragraphs", "bullets"):
            items = section.get(field, []) or []
            if not isinstance(items, list):
                raise ValueError(f"Section {field} must be a list.")
            for item in items:
                if not _content(item):
                    raise ValueError("Resume section content cannot be empty.")

    for record in _records(resume_data, "employment_history"):
        for field in ("job_title", "employer", "employment_dates"):
            if not _content(record.get(field)):
                raise ValueError(f"Employment record is missing {field}.")
        if not isinstance(record.get("bullets", []) or [], list):
            raise ValueError("Employment bullets must be a list.")

    for record in _records(resume_data, "projects"):
        if not _content(record.get("project_name")):
            raise ValueError("Project record is missing project_name.")
        if not isinstance(record.get("responsibilities", []) or [], list):
            raise ValueError("Project responsibilities must be a list.")

    for record in _records(resume_data, "education"):
        if not _content(record.get("degree")) or not _content(record.get("institution")):
            raise ValueError("Education record requires degree and institution.")


def _iter_resume_blocks(resume_data: dict[str, Any]):
    """Yield blocks in a conventional single-column ATS section order."""
    sections = []
    for section in resume_data.get("sections", []) or []:
        if hasattr(section, "model_dump"):
            section = section.model_dump()
        if not isinstance(section, dict):
            raise ValueError("Each resume section must be an object.")
        heading = _content(section.get("heading")).strip()
        normalized = re.sub(r"[^a-z0-9 ]", "", heading.lower())
        sections.append((normalized, section))

    def find_section(*terms: str):
        for index, (heading, section) in enumerate(sections):
            if any(term in heading for term in terms):
                return index, section
        return None, None

    used = set()

    # Lead with summary and skills.
    for terms in (("professional summary", "summary", "profile"),
                  ("technical skills", "skills", "core competencies")):
        index, section = find_section(*terms)
        if section is not None and index not in used:
            used.add(index)
            yield "section", section

    employment = _records(resume_data, "employment_history")
    if employment:
        yield "heading", "PROFESSIONAL EXPERIENCE"
        for item in employment:
            yield "employment", item

    projects = _records(resume_data, "projects")
    if projects:
        yield "heading", "PROJECTS"
        for item in projects:
            yield "project", item

    education = _records(resume_data, "education")
    if education:
        yield "heading", "EDUCATION"
        for item in education:
            yield "education", item

    # Certifications and any other candidate-provided sections follow.
    for index, (_, section) in enumerate(sections):
        heading = _content(section.get("heading")).strip().lower()
        if index in used:
            continue
        if "professional experience" in heading or heading in ("experience", "work experience"):
            if employment:
                continue
        if heading in ("projects", "project") and projects:
            continue
        if "education" in heading and education:
            continue
        yield "section", section


def _add_docx_heading(document: Document, text: str) -> None:
    p = document.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    # Keep each section heading with the first paragraph/entry below it.
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text.upper())
    run.bold = True
    run.font.name = "Arial"
    run.font.size = Pt(11)


def _add_docx_bullets(document: Document, values: list[Any]) -> None:
    for value in values or []:
        text = _content(value)
        if text:
            p = document.add_paragraph(style="List Bullet")
            p.paragraph_format.left_indent = Inches(0.20)
            p.paragraph_format.space_after = Pt(2)
            p.add_run(text)


def generate_resume_docx(resume_data: dict[str, Any]) -> bytes:
    """Generate a single-column ATS-friendly Word resume as bytes."""
    validate_resume_data(resume_data)
    document = Document()
    page = document.sections[0]
    page.top_margin = Inches(0.55)
    page.bottom_margin = Inches(0.55)
    page.left_margin = Inches(0.70)
    page.right_margin = Inches(0.70)

    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(3)

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(_content(resume_data["name"]))
    r.bold = True
    r.font.name = "Arial"
    r.font.size = Pt(17)

    contact = [_content(x) for x in resume_data.get("contact", []) or []]
    contact = [x for x in contact if x]
    if contact:
        p = document.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(" | ".join(contact))
        r.font.name = "Arial"
        r.font.size = Pt(9)

    for kind, data in _iter_resume_blocks(resume_data):
        if kind == "heading":
            _add_docx_heading(document, data)
        elif kind == "section":
            _add_docx_heading(document, _content(data.get("heading")))
            for value in data.get("paragraphs", []) or []:
                text = _content(value)
                if text:
                    document.add_paragraph(text)
            _add_docx_bullets(document, data.get("bullets", []))
        elif kind == "employment":
            title = _content(data.get("job_title"))
            employer = _content(data.get("employer"))
            dates = _content(data.get("employment_dates"))
            location = _content(data.get("location"))
            p = document.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(1)
            r = p.add_run(title)
            r.bold = True
            p.add_run(f" | {employer}")
            p.add_run(f" | {dates}")
            if location:
                p.add_run(f" | {location}")
            _add_docx_bullets(document, data.get("bullets", []))
        elif kind == "project":
            p = document.add_paragraph()
            p.paragraph_format.space_before = Pt(3)
            r = p.add_run(_content(data.get("project_name")))
            r.bold = True
            description = _content(data.get("description"))
            if description:
                document.add_paragraph(description)
            _add_docx_bullets(document, data.get("responsibilities", []))
        elif kind == "education":
            degree = _content(data.get("degree"))
            institution = _content(data.get("institution"))
            dates = _content(data.get("education_dates"))
            location = _content(data.get("location"))
            p = document.add_paragraph()
            # Education is one logical entry: do not split degree,
            # institution, dates, and location across pages.
            p.paragraph_format.keep_together = True
            r = p.add_run(degree)
            r.bold = True
            p.add_run(f" | {institution}")
            if dates:
                p.add_run(f" | {dates}")
            if location:
                p.add_run(f" | {location}")

    output = BytesIO()
    document.save(output)
    return output.getvalue()


def escape_pdf_text(value: str) -> str:
    """Escape XML special characters for ReportLab Paragraph."""
    return (value.replace("&", "&amp;")
                 .replace("<", "&lt;")
                 .replace(">", "&gt;"))


def _pdf_paragraph(value: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape_pdf_text(_content(value)), style)


def generate_resume_pdf(resume_data: dict[str, Any]) -> bytes:
    """Generate a single-column ATS-friendly PDF resume as bytes."""
    validate_resume_data(resume_data)
    output = BytesIO()
    pdf = SimpleDocTemplate(
        output, pagesize=LETTER,
        rightMargin=0.70 * inch, leftMargin=0.70 * inch,
        topMargin=0.55 * inch, bottomMargin=0.55 * inch,
        title=f"{_content(resume_data['name'])} - Resume",
        author=_content(resume_data["name"]),
    )
    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "CandidateName", parent=styles["Normal"], fontName="Helvetica-Bold",
        fontSize=16, leading=19, alignment=TA_CENTER, spaceAfter=4,
    )
    contact_style = ParagraphStyle(
        "ContactInformation", parent=styles["Normal"], fontName="Helvetica",
        fontSize=8.5, leading=11, alignment=TA_CENTER, spaceAfter=8,
    )
    heading_style = ParagraphStyle(
        "ResumeHeading", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=10.5, leading=13, alignment=TA_LEFT, textColor=colors.black,
        spaceBefore=8, spaceAfter=4, keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "ResumeBody", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=9, leading=11.5, spaceAfter=3,
    )
    story = [_pdf_paragraph(resume_data["name"], name_style)]

    contact = [_content(x) for x in resume_data.get("contact", []) or []]
    contact = [x for x in contact if x]
    if contact:
        story.append(Paragraph(" | ".join(escape_pdf_text(x) for x in contact), contact_style))

    for kind, data in _iter_resume_blocks(resume_data):
        if kind == "heading":
            story.append(_pdf_paragraph(data.upper(), heading_style))
        elif kind == "section":
            story.append(_pdf_paragraph(_content(data.get("heading")).upper(), heading_style))
            for value in data.get("paragraphs", []) or []:
                if _content(value):
                    story.append(_pdf_paragraph(value, body_style))
            bullets = [x for x in (data.get("bullets", []) or []) if _content(x)]
            if bullets:
                story.append(ListFlowable(
                    [ListItem(_pdf_paragraph(x, body_style)) for x in bullets],
                    bulletType="bullet", leftIndent=16,
                    bulletFontName="Helvetica", bulletFontSize=7,
                ))
        elif kind == "employment":
            title = _content(data.get("job_title"))
            employer = _content(data.get("employer"))
            dates = _content(data.get("employment_dates"))
            location = _content(data.get("location"))
            line = " | ".join(x for x in (title, employer, dates, location) if x)
            story.append(_pdf_paragraph(f"<b>{escape_pdf_text(title)}</b>" + escape_pdf_text(line[len(title):]), body_style))
            bullets = [x for x in (data.get("bullets", []) or []) if _content(x)]
            if bullets:
                story.append(ListFlowable(
                    [ListItem(_pdf_paragraph(x, body_style)) for x in bullets],
                    bulletType="bullet", leftIndent=16,
                    bulletFontName="Helvetica", bulletFontSize=7,
                ))
        elif kind == "project":
            story.append(_pdf_paragraph(f"<b>{escape_pdf_text(_content(data.get('project_name')))}</b>", body_style))
            if _content(data.get("description")):
                story.append(_pdf_paragraph(data["description"], body_style))
            bullets = [x for x in (data.get("responsibilities", []) or []) if _content(x)]
            if bullets:
                story.append(ListFlowable(
                    [ListItem(_pdf_paragraph(x, body_style)) for x in bullets],
                    bulletType="bullet", leftIndent=16,
                    bulletFontName="Helvetica", bulletFontSize=7,
                ))
        elif kind == "education":
            parts = [
                _content(data.get("degree")),
                _content(data.get("institution")),
                _content(data.get("education_dates")),
                _content(data.get("location")),
            ]
            story.append(_pdf_paragraph(" | ".join(x for x in parts if x), body_style))
        story.append(Spacer(1, 2))

    pdf.build(story)
    return output.getvalue()
