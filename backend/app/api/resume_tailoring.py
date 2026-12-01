
"""
VENARIX AI - Resume Tailoring API

Features:
1. Authenticated resume file upload.
2. Job description validation.
3. In-memory resume text extraction.
4. AI-powered resume tailoring.
5. Evidence verification.
6. Persistent tailoring draft storage in PostgreSQL.
7. Structured tailoring preview.
8. List saved tailoring drafts.
9. Retrieve an individual tailoring draft.

Original resume files are never permanently stored.
"""
from typing import Any, Literal

from pydantic import BaseModel, Field
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import Response
from sqlalchemy import exc
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.models import User, ResumeTailoringDraft
from app.db.session import get_db

from app.services.resume_service import (
    MAX_RESUME_SIZE_BYTES,
    process_resume_file,
)

from app.services.resume_tailoring_service import (
    tailor_resume_to_job,
)
from app.services.resume_document_service import (
    generate_resume_docx,
    generate_resume_pdf,
)


router = APIRouter(
    prefix="/resumes",
    tags=["resume-tailoring"],
)

class TailoringDraftReviewRequest(BaseModel):
    edits: dict[str, Any] = Field(default_factory=dict)

    decisions: dict[str, Literal["approved", "rejected"]] = Field(
        default_factory=dict
    )

    candidate_notes: str | None = None

    class Config:
        extra = "forbid"

def get_tailoring_http_status(error: RuntimeError) -> int:
    message = str(error).lower()

    if "http 429" in message:
        return status.HTTP_429_TOO_MANY_REQUESTS

    if "http 503" in message:
        return status.HTTP_503_SERVICE_UNAVAILABLE

    if "not configured" in message:
        return status.HTTP_503_SERVICE_UNAVAILABLE

    return status.HTTP_502_BAD_GATEWAY


# ============================================================
# API 1: Generate and save a resume tailoring draft
# ============================================================

@router.post(
    "/tailor",
    status_code=status.HTTP_200_OK,
    summary="Generate and save an evidence-verified resume tailoring draft",
)
async def tailor_resume(
    file: UploadFile = File(...),
    job_description: str = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        # STEP 1: Validate job description

        if not job_description or not job_description.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Job description cannot be empty.",
            )

        cleaned_job_description = job_description.strip()

        if len(cleaned_job_description) < 50:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Please provide a complete job description "
                    "containing at least 50 characters."
                ),
            )

        if len(cleaned_job_description) > 20000:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Job description cannot exceed 20,000 characters.",
            )

        # STEP 2: Read resume in memory

        content = await file.read(MAX_RESUME_SIZE_BYTES + 1)

        # STEP 3: Extract resume text

        extracted_text = process_resume_file(
            filename=file.filename,
            content=content,
        )

        # STEP 4: Generate evidence-verified tailoring proposal

        draft = await tailor_resume_to_job(
            extracted_text=extracted_text,
            job_description=cleaned_job_description,
        )

        # STEP 5: Save tailoring proposal in PostgreSQL

        saved_draft = ResumeTailoringDraft(
            user_id=current_user.id,
            original_filename=file.filename or "uploaded_resume",
            target_role=draft.target_role,
            job_description=cleaned_job_description,
            draft_json=draft.model_dump(mode="json"),
            review_json={},
            status="draft",
        )

        db.add(saved_draft)
        db.commit()
        db.refresh(saved_draft)

        # STEP 6: Return saved draft and preview

        return {
            "message": (
                "Resume tailoring preview generated, "
                "evidence verified, and saved successfully."
            ),
            "draft_id": str(saved_draft.id),
            "filename": file.filename,
            "resume_character_count": len(extracted_text),
            "job_description_character_count": len(
                cleaned_job_description
            ),
            "status": saved_draft.status,
            "tailoring_preview": draft.model_dump(mode="json"),
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except RuntimeError as error:
        raise HTTPException(
            status_code=get_tailoring_http_status(error),
            detail=str(error),
        ) from error

    except exc.SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save the resume tailoring draft.",
        ) from error

    finally:
        await file.close()


# ============================================================
# API 2: List saved tailoring drafts for the logged-in user
# ============================================================

@router.get(
    "/tailoring-drafts",
    status_code=status.HTTP_200_OK,
    summary="List the logged-in user's saved resume tailoring drafts",
)
def list_tailoring_drafts(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        query = db.query(ResumeTailoringDraft).filter(
            ResumeTailoringDraft.user_id == current_user.id
        )

        total = query.count()

        drafts = (
            query
            .order_by(ResumeTailoringDraft.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "drafts": [
                {
                    "draft_id": str(draft.id),
                    "filename": draft.original_filename,
                    "target_role": draft.target_role,
                    "status": draft.status,
                    "created_at": (
                        draft.created_at.isoformat()
                        if draft.created_at else None
                    ),
                    "updated_at": (
                        draft.updated_at.isoformat()
                        if draft.updated_at else None
                    ),
                }
                for draft in drafts
            ],
        }

    except exc.SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve resume tailoring drafts.",
        ) from error


# ============================================================
# API 3: Retrieve one saved tailoring draft
# ============================================================

@router.get(
    "/tailoring-drafts/{draft_id}",
    status_code=status.HTTP_200_OK,
    summary="Retrieve an individual saved resume tailoring draft",
)
def get_tailoring_draft(
    draft_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        draft = (
            db.query(ResumeTailoringDraft)
            .filter(
                ResumeTailoringDraft.id == draft_id,
                ResumeTailoringDraft.user_id == current_user.id,
            )
            .first()
        )

        # Return 404 both when the draft does not exist
        # and when it belongs to another user.

        if draft is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume tailoring draft not found.",
            )

        return {
            "draft_id": str(draft.id),
            "filename": draft.original_filename,
            "target_role": draft.target_role,
            "job_description": draft.job_description,
            "status": draft.status,
            "tailoring_preview": draft.draft_json,
            "review": draft.review_json,
            "created_at": (
                draft.created_at.isoformat()
                if draft.created_at else None
            ),
            "updated_at": (
                draft.updated_at.isoformat()
                if draft.updated_at else None
            ),
        }

    except HTTPException:
        raise

    except exc.SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve the resume tailoring draft.",
        ) from error

    
# ============================================================
# API 4: Update candidate edits and review decisions
# ============================================================

@router.patch(
    "/tailoring-drafts/{draft_id}",
    status_code=status.HTTP_200_OK,
    summary="Save candidate edits and review decisions",
)
def update_tailoring_draft(
    draft_id: UUID,
    request: TailoringDraftReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        draft = (
            db.query(ResumeTailoringDraft)
            .filter(
                ResumeTailoringDraft.id == draft_id,
                ResumeTailoringDraft.user_id == current_user.id,
            )
            .first()
        )

        if draft is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume tailoring draft not found.",
            )

        if not (
            request.edits
            or request.decisions
            or request.candidate_notes is not None
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one review change must be provided.",
            )

        # Preserve existing review information.
        review_data = dict(draft.review_json or {})

        # Merge new edits with previously saved edits.
        existing_edits = dict(review_data.get("edits", {}))
        existing_edits.update(request.edits)

        # Merge new decisions with previously saved decisions.
        existing_decisions = dict(review_data.get("decisions", {}))
        existing_decisions.update(request.decisions)

        review_data["edits"] = existing_edits
        review_data["decisions"] = existing_decisions

        if request.candidate_notes is not None:
            review_data["candidate_notes"] = request.candidate_notes

        from datetime import datetime, timezone

        review_data["last_reviewed_at"] = (
            datetime.now(timezone.utc).isoformat()
        )

        draft.review_json = review_data

        # Do not mark the draft approved automatically.
        draft.status = "in_review"

        db.commit()
        db.refresh(draft)

        return {
            "message": "Candidate review changes saved successfully.",
            "draft_id": str(draft.id),
            "status": draft.status,
            "review": draft.review_json,
            "updated_at": (
                draft.updated_at.isoformat()
                if draft.updated_at else None
            ),
        }

    except HTTPException:
        raise

    except exc.SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save candidate review changes.",
        ) from error



# ============================================================
# APPROVAL HELPERS
# ============================================================

def _review_item(item: Any, key: str, decisions: dict, edits: dict):
    """Return approved plain text for one evidence-backed item, or None."""
    if not isinstance(item, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Resume item '{key}' is invalid.",
        )

    decision = decisions.get(key)
    if decision not in ("approved", "rejected"):
        return None

    if decision == "rejected":
        return None

    original = item.get("content", "")
    value = edits.get(key, original)
    if not isinstance(value, str) or not value.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Approved resume item '{key}' cannot be empty.",
        )
    return value.strip()


def _required_decision_keys(proposal: dict) -> list[str]:
    """Build decision keys for every visible item, including structured records."""
    keys = ["name"]

    contact = proposal.get("contact", [])
    sections = proposal.get("sections", [])
    employment = proposal.get("employment_history", [])
    projects = proposal.get("projects", [])
    education = proposal.get("education", [])

    for field, value in (
        ("contact", contact),
        ("sections", sections),
        ("employment_history", employment),
        ("projects", projects),
        ("education", education),
    ):
        if not isinstance(value, list):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Resume {field} data must be a list.",
            )

    keys.extend(f"contact.{i}" for i in range(len(contact)))

    for i, section in enumerate(sections):
        if not isinstance(section, dict):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Resume section data is invalid.",
            )
        for field in ("paragraphs", "bullets"):
            items = section.get(field, [])
            if not isinstance(items, list):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Resume section {field} must be a list.",
                )
            keys.extend(f"sections.{i}.{field}.{j}" for j in range(len(items)))

    employment_fields = ("job_title", "employer", "employment_dates", "location")
    for i, record in enumerate(employment):
        if not isinstance(record, dict):
            raise HTTPException(status_code=400, detail="Employment record is invalid.")
        for field in employment_fields:
            if record.get(field) is not None:
                keys.append(f"employment_history.{i}.{field}")
        bullets = record.get("bullets", [])
        if not isinstance(bullets, list):
            raise HTTPException(status_code=400, detail="Employment bullets must be a list.")
        keys.extend(f"employment_history.{i}.bullets.{j}" for j in range(len(bullets)))

    for i, record in enumerate(projects):
        if not isinstance(record, dict):
            raise HTTPException(status_code=400, detail="Project record is invalid.")
        for field in ("project_name", "description"):
            if record.get(field) is not None:
                keys.append(f"projects.{i}.{field}")
        responsibilities = record.get("responsibilities", [])
        if not isinstance(responsibilities, list):
            raise HTTPException(status_code=400, detail="Project responsibilities must be a list.")
        keys.extend(f"projects.{i}.responsibilities.{j}" for j in range(len(responsibilities)))

    for i, record in enumerate(education):
        if not isinstance(record, dict):
            raise HTTPException(status_code=400, detail="Education record is invalid.")
        for field in ("degree", "institution", "education_dates", "location"):
            if record.get(field) is not None:
                keys.append(f"education.{i}.{field}")

    return keys


def _build_approved_resume(proposal: dict, decisions: dict, edits: dict) -> dict:
    """Build the plain-text document payload from candidate-approved content."""
    required = _required_decision_keys(proposal)
    missing = [key for key in required if decisions.get(key) not in ("approved", "rejected")]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Please approve or reject every resume item before final approval.",
                "pending_items": missing,
                "pending_count": len(missing),
            },
        )

    approved_name = _review_item(proposal.get("name"), "name", decisions, edits)
    if not approved_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Candidate name must be approved.",
        )

    approved = {
        "name": approved_name,
        "contact": [],
        "sections": [],
        "employment_history": [],
        "projects": [],
        "education": [],
    }

    for i, item in enumerate(proposal.get("contact", [])):
        value = _review_item(item, f"contact.{i}", decisions, edits)
        if value:
            approved["contact"].append(value)

    for i, section in enumerate(proposal.get("sections", [])):
        out = {"heading": section.get("heading", ""), "paragraphs": [], "bullets": []}
        for field in ("paragraphs", "bullets"):
            for j, item in enumerate(section.get(field, [])):
                value = _review_item(item, f"sections.{i}.{field}.{j}", decisions, edits)
                if value:
                    out[field].append(value)
        if out["paragraphs"] or out["bullets"]:
            approved["sections"].append(out)

    for i, record in enumerate(proposal.get("employment_history", [])):
        out = {"job_title": None, "employer": None, "employment_dates": None,
               "location": None, "bullets": []}
        for field in ("job_title", "employer", "employment_dates", "location"):
            if record.get(field) is not None:
                out[field] = _review_item(
                    record[field], f"employment_history.{i}.{field}", decisions, edits
                )
        for j, item in enumerate(record.get("bullets", [])):
            value = _review_item(
                item, f"employment_history.{i}.bullets.{j}", decisions, edits
            )
            if value:
                out["bullets"].append(value)
        # A role is retained only when its core identifying fields are approved.
        if out["job_title"] and out["employer"] and out["employment_dates"]:
            approved["employment_history"].append(out)

    for i, record in enumerate(proposal.get("projects", [])):
        out = {"project_name": None, "description": None, "responsibilities": []}
        for field in ("project_name", "description"):
            if record.get(field) is not None:
                out[field] = _review_item(
                    record[field], f"projects.{i}.{field}", decisions, edits
                )
        for j, item in enumerate(record.get("responsibilities", [])):
            value = _review_item(
                item, f"projects.{i}.responsibilities.{j}", decisions, edits
            )
            if value:
                out["responsibilities"].append(value)
        if out["project_name"]:
            approved["projects"].append(out)

    for i, record in enumerate(proposal.get("education", [])):
        out = {"degree": None, "institution": None, "education_dates": None, "location": None}
        for field in ("degree", "institution", "education_dates", "location"):
            if record.get(field) is not None:
                out[field] = _review_item(
                    record[field], f"education.{i}.{field}", decisions, edits
                )
        if out["degree"] and out["institution"]:
            approved["education"].append(out)

    if not (approved["sections"] or approved["employment_history"]
            or approved["projects"] or approved["education"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one approved resume section or structured record is required.",
        )
    return approved


# ============================================================
# API 5: Formal candidate approval
# ============================================================

@router.post(
    "/tailoring-drafts/{draft_id}/approve",
    status_code=status.HTTP_200_OK,
    summary="Approve a fully reviewed ATS resume draft",
)
def approve_tailoring_draft(
    draft_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        draft = (
            db.query(ResumeTailoringDraft)
            .filter(
                ResumeTailoringDraft.id == draft_id,
                ResumeTailoringDraft.user_id == current_user.id,
            )
            .with_for_update()
            .first()
        )
        if draft is None:
            raise HTTPException(status_code=404, detail="Resume tailoring draft not found.")
        if draft.status != "in_review":
            raise HTTPException(
                status_code=400,
                detail="Only drafts with status 'in_review' can be approved.",
            )

        proposal = draft.draft_json or {}
        review_data = dict(draft.review_json or {})
        decisions = review_data.get("decisions", {})
        edits = review_data.get("edits", {})
        if not isinstance(proposal, dict) or not isinstance(decisions, dict) or not isinstance(edits, dict):
            raise HTTPException(status_code=400, detail="Resume draft or review data is invalid.")

        approved_resume = _build_approved_resume(proposal, decisions, edits)

        from datetime import datetime, timezone
        review_data["approved_resume"] = approved_resume
        review_data["approved_at"] = datetime.now(timezone.utc).isoformat()
        draft.review_json = review_data
        draft.status = "approved"
        db.commit()
        db.refresh(draft)

        return {
            "message": "ATS resume draft has been formally approved.",
            "draft_id": str(draft.id),
            "target_role": draft.target_role,
            "status": draft.status,
            "approved_at": review_data["approved_at"],
        }
    except HTTPException:
        raise
    except exc.SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to approve the resume tailoring draft.",
        ) from error


# ============================================================
# API 6: Download the approved resume as DOCX or PDF
# ============================================================

def _get_approved_resume_or_404(draft_id: UUID, current_user: User, db: Session) -> tuple:
    draft = (
        db.query(ResumeTailoringDraft)
        .filter(
            ResumeTailoringDraft.id == draft_id,
            ResumeTailoringDraft.user_id == current_user.id,
        )
        .first()
    )
    if draft is None:
        raise HTTPException(status_code=404, detail="Resume tailoring draft not found.")
    if draft.status != "approved":
        raise HTTPException(status_code=400, detail="Approve the resume before downloading.")
    approved_resume = (draft.review_json or {}).get("approved_resume")
    if not isinstance(approved_resume, dict):
        raise HTTPException(status_code=400, detail="Approved resume content is unavailable.")
    return draft, approved_resume


@router.get(
    "/tailoring-drafts/{draft_id}/download/docx",
    summary="Download the approved resume as a Word document",
)
def download_approved_resume_docx(
    draft_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        draft, resume_data = _get_approved_resume_or_404(draft_id, current_user, db)
        content = generate_resume_docx(resume_data)
        filename = f"VENARIX_{draft.target_role.replace(' ', '_')}.docx"
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except HTTPException:
        raise
    except (ValueError, exc.SQLAlchemyError) as error:
        raise HTTPException(status_code=500, detail="Unable to generate the approved DOCX resume.") from error


@router.get(
    "/tailoring-drafts/{draft_id}/download/pdf",
    summary="Download the approved resume as a PDF document",
)
def download_approved_resume_pdf(
    draft_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        draft, resume_data = _get_approved_resume_or_404(draft_id, current_user, db)
        content = generate_resume_pdf(resume_data)
        filename = f"VENARIX_{draft.target_role.replace(' ', '_')}.pdf"
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except HTTPException:
        raise
    except (ValueError, exc.SQLAlchemyError) as error:
        raise HTTPException(status_code=500, detail="Unable to generate the approved PDF resume.") from error
