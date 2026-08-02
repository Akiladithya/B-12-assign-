import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

# Base class for SQLAlchemy models
Base = declarative_base()

def check_postgres_connection(url: str) -> bool:
    """Verifies if PostgreSQL is online and accepting connections."""
    if not url.startswith("postgresql"):
        return False
    try:
        # Try a quick test connection
        temp_engine = create_engine(url, connect_args={"connect_timeout": 2})
        with temp_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        temp_engine.dispose()
        return True
    except Exception as e:
        logger.info(f"PostgreSQL connection test failed: {e}")
        return False

# Determine active database URL
db_url = settings.DATABASE_URL
is_postgres_online = check_postgres_connection(db_url)

if not is_postgres_online:
    logger.warning("PostgreSQL is offline. Falling back to persistent local SQLite database: lenny_local.db")
    db_url = "sqlite:///lenny_local.db"

# Create central database engine
try:
    connect_args = {}
    if db_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
        
    engine = create_engine(
        db_url,
        pool_pre_ping=True,
        connect_args=connect_args
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
except Exception as e:
    logger.critical(f"Failed to create central database engine: {e}")
    logger.warning("Falling back to SQLite in-memory engine. Data will not persist!")
    engine = create_engine("sqlite:///:memory:", pool_pre_ping=True, connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Configure Horizontal Database Shards
shards = []
shard_engines = []

sharded_urls = [
    db_url + "_shard_0" if db_url.startswith("postgresql") else "sqlite:///lenny_shard_0.db",
    db_url + "_shard_1" if db_url.startswith("postgresql") else "sqlite:///lenny_shard_1.db"
]

for idx, url in enumerate(sharded_urls):
    try:
        connect_args = {}
        if url.startswith("sqlite"):
            connect_args = {"check_same_thread": False}
            
        eng = create_engine(
            url,
            pool_pre_ping=True,
            connect_args=connect_args
        )
        shard_engines.append(eng)
        shards.append(sessionmaker(autocommit=False, autoflush=False, bind=eng))
        logger.info(f"Database Shard {idx} configured successfully at {url}.")
    except Exception as e:
        logger.critical(f"Failed to configure database shard {idx}: {e}")
        # Fallback to in-memory shard
        eng = create_engine(f"sqlite:///:memory_shard_{idx}:", pool_pre_ping=True, connect_args={"check_same_thread": False})
        shard_engines.append(eng)
        shards.append(sessionmaker(autocommit=False, autoflush=False, bind=eng))

def get_db():
    """
    FastAPI dependency that provides a central transactional database session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
