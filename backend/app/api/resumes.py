
"""
VENARIX AI - Resume API

Features:
1. Resume Upload and Analysis
2. Job Description Matching
3. Downloadable Job Match Word Report

Resume files and generated reports are processed in memory.
No permanent file storage.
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

from fastapi.responses import Response

from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user
from app.db.models import User

from app.services.resume_service import (
    MAX_RESUME_SIZE_BYTES,
    process_resume_file,
)

from app.services.gemini_service import (
    JobDescriptionMatch,
    analyze_resume,
    match_resume_to_job,
)

from app.services.report_service import (
    create_job_match_report,
)


# ==========================================
# STEP 1: API ROUTER
# ==========================================

router = APIRouter(
    prefix="/resumes",
    tags=["resumes"],
)


# ==========================================
# STEP 2: REPORT REQUEST MODEL
# ==========================================

class JobMatchReportRequest(BaseModel):

    filename: str = Field(
        min_length=1,
        max_length=255,
    )

    match: JobDescriptionMatch

    model_config = {
        "extra": "forbid",
    }


# ==========================================
# STEP 3: GEMINI ERROR STATUS HANDLING
# ==========================================

def get_gemini_http_status(
    error: RuntimeError,
) -> int:

    message = str(error).lower()

    if "http 429" in message:
        return status.HTTP_429_TOO_MANY_REQUESTS

    if "http 503" in message:
        return status.HTTP_503_SERVICE_UNAVAILABLE

    if "not configured" in message:
        return status.HTTP_500_INTERNAL_SERVER_ERROR

    return status.HTTP_502_BAD_GATEWAY


# ==========================================
# STEP 4: RESUME UPLOAD AND ANALYSIS
# ==========================================

@router.post(
    "/upload",
    status_code=status.HTTP_200_OK,
)
async def upload_resume(

    file: UploadFile = File(...),

    current_user: User = Depends(get_current_user),

):

    try:

        # Read uploaded file into memory
        content = await file.read(
            MAX_RESUME_SIZE_BYTES + 1
        )

        # Extract resume text
        extracted_text = process_resume_file(
            filename=file.filename,
            content=content,
        )

        # Analyze resume with Gemini
        analysis = await analyze_resume(
            extracted_text
        )

        return {

            "message": (
                "Resume uploaded, processed "
                "and analyzed successfully."
            ),

            "filename": file.filename,

            "extracted_text": extracted_text,

            "character_count": len(extracted_text),

            "analysis": analysis.model_dump(),

        }

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:

        raise HTTPException(
            status_code=get_gemini_http_status(exc),
            detail=str(exc),
        ) from exc

    finally:

        await file.close()


# ==========================================
# STEP 5: JOB DESCRIPTION MATCHING
# ==========================================

@router.post(
    "/match-job",
    status_code=status.HTTP_200_OK,
)
async def match_resume_to_job_description(

    file: UploadFile = File(...),

    job_description: str = Form(...),

    current_user: User = Depends(get_current_user),

):

    try:

        # Validate job description
        if not job_description or not job_description.strip():

            raise ValueError(
                "Job description cannot be empty."
            )

        if len(job_description.strip()) < 50:

            raise ValueError(
                "Please provide a complete job description "
                "containing at least 50 characters."
            )

        if len(job_description) > 20000:

            raise ValueError(
                "Job description cannot exceed 20,000 characters."
            )

        # Read resume into memory
        content = await file.read(
            MAX_RESUME_SIZE_BYTES + 1
        )

        # Extract resume text
        extracted_text = process_resume_file(
            filename=file.filename,
            content=content,
        )

        # Match resume against job description
        match_result = await match_resume_to_job(

            extracted_text=extracted_text,

            job_description=job_description.strip(),

        )

        return {

            "message": (
                "Resume and job description "
                "matched successfully."
            ),

            "filename": file.filename,

            "resume_character_count": len(extracted_text),

            "job_description_character_count": len(
                job_description.strip()
            ),

            "match": match_result.model_dump(),

        }

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:

        raise HTTPException(
            status_code=get_gemini_http_status(exc),
            detail=str(exc),
        ) from exc

    finally:

        await file.close()


# ==========================================
# STEP 6: DOWNLOAD JOB MATCH WORD REPORT
# ==========================================

@router.post(
    "/match-job/report",
    status_code=status.HTTP_200_OK,
    responses={
        200: {
            "description": "Downloadable Word job match report",
            "content": {
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document": {}
            },
        }
    },
)
async def download_job_match_report(

    request: JobMatchReportRequest,

    current_user: User = Depends(get_current_user),

):
    """
    Generate a Word document from an existing
    job matching response.

    This endpoint does not call Gemini again.
    It does not permanently save the report.
    """

    try:

        # Generate the document in memory
        report_stream = create_job_match_report(

            filename=request.filename,

            match_data=request.match.model_dump(),

        )

        # Extract document bytes
        report_content = report_stream.getvalue()

        report_stream.close()

        # Return the Word document as a download
        return Response(

            content=report_content,

            media_type=(
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            ),

            headers={

                "Content-Disposition": (
                    'attachment; filename="VENARIX_Job_Match_Report.docx"'
                ),

                "Cache-Control": "no-store",

                "X-Content-Type-Options": "nosniff",

            },

        )

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to generate the job match report.",
        ) from exc
