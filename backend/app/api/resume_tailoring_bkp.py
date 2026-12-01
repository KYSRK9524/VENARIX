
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

Original resume files are never permanently stored.
"""

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy import exc
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.models import User, ResumeTailoringDraft
from app.db.session import get_db

from app.services.resume_service import (
    MAX_RESUME_SIZE_BYTES,
    process_resume_file,
)

from backend.app.services.resume_tailoring_service_bkp import (
    tailor_resume_to_job,
)


router = APIRouter(
    prefix="/resumes",
    tags=["resume-tailoring"],
)


def get_tailoring_http_status(error: RuntimeError) -> int:
    message = str(error).lower()

    if "http 429" in message:
        return status.HTTP_429_TOO_MANY_REQUESTS

    if "http 503" in message:
        return status.HTTP_503_SERVICE_UNAVAILABLE

    if "not configured" in message:
        return status.HTTP_503_SERVICE_UNAVAILABLE

    return status.HTTP_502_BAD_GATEWAY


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

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=get_tailoring_http_status(exc),
            detail=str(exc),
        ) from exc

    except exc.SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save the resume tailoring draft.",
        ) from error

    finally:
        await file.close()
