
"""
VENARIX AI - Job Match Report Generator

Responsibilities:
1. Generate a professional Word report.
2. Include the evidence-based job match score.
3. Display matched, partially matched and
   not-evidenced requirements.
4. Include resume evidence and assessments.
5. Include recommendations and interview preparation.
6. Generate the document entirely in memory.

No permanent report storage.
"""

from io import BytesIO
from datetime import datetime, timezone

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


# ==========================================
# STEP 1: REPORT COLORS
# ==========================================

NAVY = "102A4C"
BLUE = "078FD8"
LIGHT_BLUE = "EAF4FC"
GREEN = "168653"
LIGHT_GREEN = "E9F7EF"
AMBER = "B77900"
LIGHT_AMBER = "FFF5DC"
RED = "C44242"
LIGHT_RED = "FCECEC"
GRAY = "617086"
LIGHT_GRAY = "F2F5F8"
WHITE = "FFFFFF"


# ==========================================
# STEP 2: DOCUMENT FORMATTING HELPERS
# ==========================================

def set_cell_shading(cell, fill: str) -> None:
    """Apply background shading to a Word table cell."""

    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)

    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_text_color(
    cell,
    color: str,
    bold: bool = False,
) -> None:
    """Format all runs in a table cell."""

    for paragraph in cell.paragraphs:

        for run in paragraph.runs:

            run.font.color.rgb = RGBColor.from_string(color)
            run.font.bold = bold


def set_cell_margins(
    cell,
    top: int = 100,
    start: int = 120,
    bottom: int = 100,
    end: int = 120,
) -> None:
    """Add internal spacing to table cells."""

    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()

    tc_margins = tc_pr.first_child_found_in("w:tcMar")

    if tc_margins is None:
        tc_margins = OxmlElement("w:tcMar")
        tc_pr.append(tc_margins)

    for margin, value in [
        ("top", top),
        ("start", start),
        ("bottom", bottom),
        ("end", end),
    ]:

        node = tc_margins.find(qn(f"w:{margin}"))

        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_margins.append(node)

        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def add_section_heading(
    document: Document,
    text: str,
) -> None:
    """Add a consistently formatted report section heading."""

    paragraph = document.add_paragraph(style="Heading 1")

    paragraph.paragraph_format.space_before = Pt(16)
    paragraph.paragraph_format.space_after = Pt(7)

    run = paragraph.add_run(text)
    run.bold = True
    run.font.name = "Aptos Display"
    run.font.size = Pt(15)
    run.font.color.rgb = RGBColor.from_string(NAVY)


def add_body_text(
    document: Document,
    text: str,
) -> None:
    """Add readable body text."""

    if not text:
        return

    paragraph = document.add_paragraph()

    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.line_spacing = 1.12

    run = paragraph.add_run(str(text))
    run.font.name = "Aptos"
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor.from_string("34445A")


def add_bullet_list(
    document: Document,
    items: list[str],
) -> None:
    """Add a list of report items."""

    for item in items or []:

        paragraph = document.add_paragraph(
            style="List Bullet"
        )

        paragraph.paragraph_format.space_after = Pt(4)

        run = paragraph.add_run(str(item))

        run.font.name = "Aptos"
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor.from_string("34445A")


# ==========================================
# STEP 3: REQUIREMENT STATUS FORMATTING
# ==========================================

def get_status_style(status: str):
    """Return colors for a requirement status."""

    styles = {

        "matched": (
            "Matched",
            GREEN,
            LIGHT_GREEN,
        ),

        "partially_matched": (
            "Partially Matched",
            AMBER,
            LIGHT_AMBER,
        ),

        "not_evidenced": (
            "Not Evidenced",
            RED,
            LIGHT_RED,
        ),
    }

    return styles.get(
        status,
        (status.replace("_", " ").title(), GRAY, LIGHT_GRAY),
    )


def add_requirement_review(
    document: Document,
    requirement: dict,
    number: int,
) -> None:
    """Add one requirement and its evidence to the report."""

    title = requirement.get(
        "requirement",
        "Unnamed requirement",
    )

    priority = requirement.get(
        "priority",
        "required",
    )

    status = requirement.get(
        "status",
        "not_evidenced",
    )

    evidence = requirement.get(
        "resume_evidence",
        "",
    )

    explanation = requirement.get(
        "explanation",
        "",
    )

    label, text_color, background = get_status_style(status)

    # Requirement title
    paragraph = document.add_paragraph()

    paragraph.paragraph_format.space_before = Pt(9)
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.paragraph_format.keep_with_next = True

    run = paragraph.add_run(
        f"{number}. {title}"
    )

    run.bold = True
    run.font.name = "Aptos"
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor.from_string(NAVY)

    # Requirement classification
    paragraph = document.add_paragraph()

    paragraph.paragraph_format.space_after = Pt(5)
    paragraph.paragraph_format.keep_with_next = True

    run = paragraph.add_run(
        f"{priority.title()}  |  {label}"
    )

    run.bold = True
    run.font.name = "Aptos"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor.from_string(text_color)

    # Resume evidence
    if evidence:

        paragraph = document.add_paragraph()

        paragraph.paragraph_format.left_indent = Inches(0.18)
        paragraph.paragraph_format.right_indent = Inches(0.12)
        paragraph.paragraph_format.space_before = Pt(3)
        paragraph.paragraph_format.space_after = Pt(5)

        p_pr = paragraph._p.get_or_add_pPr()

        shading = OxmlElement("w:shd")
        shading.set(qn("w:fill"), "EAF2FA")
        p_pr.append(shading)

        run = paragraph.add_run(
            f'Resume Evidence: "{evidence}"'
        )

        run.italic = True
        run.font.name = "Aptos"
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor.from_string(NAVY)

    else:

        paragraph = document.add_paragraph()

        paragraph.paragraph_format.space_after = Pt(5)

        run = paragraph.add_run(
            "Resume Evidence: No verified supporting quotation."
        )

        run.italic = True
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor.from_string(GRAY)

    # Assessment explanation
    if explanation:

        paragraph = document.add_paragraph()

        paragraph.paragraph_format.space_after = Pt(5)

        label_run = paragraph.add_run("Assessment: ")
        label_run.bold = True
        label_run.font.color.rgb = RGBColor.from_string(NAVY)

        text_run = paragraph.add_run(explanation)
        text_run.font.color.rgb = RGBColor.from_string("34445A")

        for run in paragraph.runs:
            run.font.name = "Aptos"
            run.font.size = Pt(9)


# ==========================================
# STEP 4: MATCH SUMMARY TABLE
# ==========================================

def add_summary_table(
    document: Document,
    match: dict,
) -> None:
    """Create a compact match summary table."""

    rows = [
        (
            "Matched",
            len(match.get("matched_requirements", [])),
            GREEN,
            LIGHT_GREEN,
        ),
        (
            "Partially Matched",
            len(match.get("partially_matched_requirements", [])),
            AMBER,
            LIGHT_AMBER,
        ),
        (
            "Not Evidenced",
            len(match.get("not_evidenced_requirements", [])),
            RED,
            LIGHT_RED,
        ),
    ]

    table = document.add_table(
        rows=2,
        cols=3,
    )

    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    for column, (label, count, color, fill) in enumerate(rows):

        header_cell = table.cell(0, column)
        value_cell = table.cell(1, column)

        header_cell.text = label
        value_cell.text = str(count)

        set_cell_shading(header_cell, NAVY)
        set_cell_text_color(
            header_cell,
            WHITE,
            True,
        )

        set_cell_shading(value_cell, fill)
        set_cell_text_color(
            value_cell,
            color,
            True,
        )

        for cell in (header_cell, value_cell):

            cell.vertical_alignment = (
                WD_CELL_VERTICAL_ALIGNMENT.CENTER
            )

            set_cell_margins(cell)

            for paragraph in cell.paragraphs:
                paragraph.alignment = (
                    WD_ALIGN_PARAGRAPH.CENTER
                )


# ==========================================
# STEP 5: CREATE JOB MATCH WORD REPORT
# ==========================================

def create_job_match_report(
    filename: str,
    match_data: dict,
) -> BytesIO:
    """
    Generate a professional Word job-match report
    entirely in memory.

    Args:
        filename: Original resume filename.
        match_data: Serialized JobDescriptionMatch response.

    Returns:
        BytesIO containing the generated DOCX document.
    """

    if not isinstance(match_data, dict):
        raise ValueError(
            "Job matching report data must be an object."
        )

    # Create an in-memory Word document
    document = Document()

    section = document.sections[0]

    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    # Default document font
    normal_style = document.styles["Normal"]

    normal_style.font.name = "Aptos"
    normal_style.font.size = Pt(10)
    normal_style.font.color.rgb = (
        RGBColor.from_string("34445A")
    )

    # --------------------------------------
    # HEADER
    # --------------------------------------

    header = section.header

    header_paragraph = header.paragraphs[0]

    header_paragraph.alignment = (
        WD_ALIGN_PARAGRAPH.RIGHT
    )

    header_run = header_paragraph.add_run(
        "VENARIX AI  |  CAREER INTELLIGENCE"
    )

    header_run.bold = True
    header_run.font.name = "Aptos"
    header_run.font.size = Pt(8)
    header_run.font.color.rgb = (
        RGBColor.from_string(BLUE)
    )

    # --------------------------------------
    # REPORT TITLE
    # --------------------------------------

    title = document.add_paragraph()

    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_before = Pt(18)
    title.paragraph_format.space_after = Pt(5)

    title_run = title.add_run(
        "JOB MATCH REPORT"
    )

    title_run.bold = True
    title_run.font.name = "Aptos Display"
    title_run.font.size = Pt(25)
    title_run.font.color.rgb = (
        RGBColor.from_string(NAVY)
    )

    subtitle = document.add_paragraph()

    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    subtitle_run = subtitle.add_run(
        "Evidence-Based Resume-to-Job Assessment"
    )

    subtitle_run.font.size = Pt(11)
    subtitle_run.font.color.rgb = (
        RGBColor.from_string(GRAY)
    )

    # --------------------------------------
    # REPORT METADATA
    # --------------------------------------

    generated_date = datetime.now(
        timezone.utc
    ).strftime("%B %d, %Y")

    add_body_text(
        document,
        f"Resume: {filename}",
    )

    add_body_text(
        document,
        f"Generated: {generated_date} (UTC)",
    )

    # --------------------------------------
    # MATCH SCORE
    # --------------------------------------

    score = int(
        match_data.get(
            "estimated_match_score",
            0,
        )
    )

    if not 0 <= score <= 100:
        raise ValueError(
            "Match score must be between 0 and 100."
        )

    score_paragraph = document.add_paragraph()

    score_paragraph.alignment = (
        WD_ALIGN_PARAGRAPH.CENTER
    )

    score_paragraph.paragraph_format.space_before = Pt(10)
    score_paragraph.paragraph_format.space_after = Pt(3)

    score_run = score_paragraph.add_run(
        f"{score}%"
    )

    score_run.bold = True
    score_run.font.name = "Aptos Display"
    score_run.font.size = Pt(32)
    score_run.font.color.rgb = (
        RGBColor.from_string(GREEN)
    )

    score_label = document.add_paragraph()

    score_label.alignment = (
        WD_ALIGN_PARAGRAPH.CENTER
    )

    label_run = score_label.add_run(
        "ESTIMATED PROFESSIONAL MATCH SCORE"
    )

    label_run.bold = True
    label_run.font.size = Pt(9)
    label_run.font.color.rgb = (
        RGBColor.from_string(NAVY)
    )

    # --------------------------------------
    # SCORE EXPLANATION
    # --------------------------------------

    add_section_heading(
        document,
        "Scoring Method",
    )

    add_body_text(
        document,
        match_data.get(
            "scoring_method",
            "Evidence-based weighted matching.",
        ),
    )

    add_body_text(
        document,
        (
            "This score is an estimate based on the "
            "resume evidence and job requirements. "
            "It is not a guaranteed ATS score or hiring prediction."
        ),
    )

    # --------------------------------------
    # MATCH SUMMARY
    # --------------------------------------

    add_section_heading(
        document,
        "Match Summary",
    )

    add_summary_table(
        document,
        match_data,
    )

    # --------------------------------------
    # OVERALL ASSESSMENT
    # --------------------------------------

    add_section_heading(
        document,
        "Overall Assessment",
    )

    add_body_text(
        document,
        match_data.get(
            "overall_match_assessment",
            "",
        ),
    )

    # --------------------------------------
    # REQUIREMENT EVIDENCE REVIEW
    # --------------------------------------

    add_section_heading(
        document,
        "Requirement Evidence Review",
    )

    requirements = match_data.get(
        "requirement_assessments",
        [],
    )

    if not isinstance(requirements, list):
        raise ValueError(
            "Requirement assessments must be a list."
        )

    if requirements:

        for number, requirement in enumerate(
            requirements,
            start=1,
        ):

            add_requirement_review(
                document,
                requirement,
                number,
            )

    else:

        add_body_text(
            document,
            "No requirement assessments were provided.",
        )

    # --------------------------------------
    # LOGISTICAL CONSIDERATIONS
    # --------------------------------------

    logistical_items = match_data.get(
        "logistical_considerations",
        [],
    )

    if logistical_items:

        document.add_page_break()

        add_section_heading(
            document,
            "Candidate Confirmation Items",
        )

        add_body_text(
            document,
            (
                "The following logistical matters are "
                "not included in the professional match score "
                "and require confirmation from the candidate."
            ),
        )

        for number, item in enumerate(
            logistical_items,
            start=1,
        ):

            add_requirement_review(
                document,
                item,
                number,
            )

    # --------------------------------------
    # RELEVANT EXPERIENCE
    # --------------------------------------

    add_section_heading(
        document,
        "Relevant Experience",
    )

    add_bullet_list(
        document,
        match_data.get(
            "relevant_experience",
            [],
        ),
    )

    # --------------------------------------
    # ROLE STRENGTHS
    # --------------------------------------

    add_section_heading(
        document,
        "Strengths for the Role",
    )

    add_bullet_list(
        document,
        match_data.get(
            "strengths_for_role",
            [],
        ),
    )

    # --------------------------------------
    # IMPROVEMENT RECOMMENDATIONS
    # --------------------------------------

    add_section_heading(
        document,
        "Improvement Recommendations",
    )

    add_bullet_list(
        document,
        match_data.get(
            "improvement_recommendations",
            [],
        ),
    )

    # --------------------------------------
    # INTERVIEW PREPARATION
    # --------------------------------------

    add_section_heading(
        document,
        "Interview Preparation",
    )

    add_bullet_list(
        document,
        match_data.get(
            "interview_preparation",
            [],
        ),
    )

    # --------------------------------------
    # FOOTER
    # --------------------------------------

    footer = section.footer

    footer_paragraph = footer.paragraphs[0]

    footer_paragraph.alignment = (
        WD_ALIGN_PARAGRAPH.CENTER
    )

    footer_run = footer_paragraph.add_run(
        "VENARIX AI  |  Your Potential. Intelligently Unlocked."
    )

    footer_run.font.size = Pt(8)
    footer_run.font.color.rgb = (
        RGBColor.from_string(GRAY)
    )

    # --------------------------------------
    # SAVE DOCUMENT IN MEMORY
    # --------------------------------------

    document_stream = BytesIO()

    document.save(document_stream)

    document_stream.seek(0)

    return document_stream
