from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker,DeclarativeBase

from app.core.config import settings

# Read database connection URL from application settings

database_url = settings.database_url


# Use Psycopg 3 as the PostgreSQL driver
if database_url.startswith("postgresql://"):
    database_url = database_url.replace(
        "postgresql://",
        "postgresql+psycopg://",
        1
    )

# Create database engine
engine=create_engine(database_url,
                         pool_pre_ping=True)

# Create database session factory
SessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

# Base class for database models
class Base(DeclarativeBase):
    pass

# Provide a database session to FastAPI endpoints
def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()
