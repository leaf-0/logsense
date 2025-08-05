"""
Database initialization script
"""

import os
import logging
from models.database import engine, Base, init_db
from models.log_models import LogEntry, AnalysisResult, Alert

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_database():
    """
    Create database and all tables
    """
    try:
        # Create data directory if it doesn't exist
        os.makedirs("../data", exist_ok=True)
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        logger.info("Database and tables created successfully")
        logger.info(f"Database location: {engine.url}")
        
        # Print table information
        tables = Base.metadata.tables.keys()
        logger.info(f"Created tables: {list(tables)}")
        
    except Exception as e:
        logger.error(f"Error creating database: {e}")
        raise

def drop_database():
    """
    Drop all tables (use with caution)
    """
    try:
        Base.metadata.drop_all(bind=engine)
        logger.info("All tables dropped successfully")
    except Exception as e:
        logger.error(f"Error dropping tables: {e}")
        raise

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "drop":
        drop_database()
    else:
        create_database()
