
import uuid
import datetime

from sqlalchemy import (
    DateTime,
    String,
    Text,
    func,
    CheckConstraint,
    ForeignKey,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import mapped_column, Mapped

from app.db.session import Base


class User(Base):
    """Database model representing an application user."""

    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "status_flag IN ('A','D')",
            name="check_status_flag",
        ),
    )

    # Unique identifier for each user
    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    # User's full name
    full_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    # User's email address
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    # Secure Argon2id password hash
    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # Account creation timestamp
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Account status: A = Active, D = Deactivated
    status_flag: Mapped[str] = mapped_column(
        String(1),
        nullable=False,
        default="A",
        server_default="A",
    )


class ResumeTailoringDraft(Base):
    """Stores AI-generated resume tailoring drafts and candidate reviews."""

    __tablename__ = "resume_tailoring_drafts"

    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'in_review', 'approved', 'completed')",
            name="check_resume_tailoring_status",
        ),
    )

    # Unique draft identifier
    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    # Owner of this resume tailoring draft
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Original uploaded filename (not the file itself)
    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # Job being targeted
    target_role: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    # Job description used for tailoring
    job_description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # Original AI-generated proposal
    draft_json: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )

    # Candidate edits and individual approval decisions
    review_json: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )

    # Overall draft workflow status
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="draft",
        server_default="draft",
    )

    # Creation timestamp
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Last modification timestamp
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
