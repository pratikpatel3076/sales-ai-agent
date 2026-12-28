import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()

# Decide which database URL to use
if settings.USE_SQLITE:
    DATABASE_URL = settings.DATABASE_SQLITE_URL
    # SQLite requires check_same_thread=False for async/websocket scenarios
    engine_kwargs = {"connect_args": {"check_same_thread": False}}
    logger.info(f"Database configuration: Using SQLite database at {DATABASE_URL}")
else:
    DATABASE_URL = settings.DATABASE_URL
    engine_kwargs = {
        "connect_args": {
            # Without this, an unreachable server blocks each request for minutes
            "connect_timeout": 5,
            # Prepared statements fail behind some connection poolers, so turn them off
            "prepare_threshold": None,
        }
    }
    logger.info(f"Database configuration: Using PostgreSQL database")

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def check_database():
    """Raise an error unless the database can be reached and has its tables."""
    # A plain SELECT 1 passes on an empty or corrupt SQLite file, so read a real table
    with engine.connect() as connection:
        connection.execute(text("SELECT 1 FROM customers LIMIT 1"))

def get_db():
    """Dependency for acquiring DB session in FastAPI endpoints."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
