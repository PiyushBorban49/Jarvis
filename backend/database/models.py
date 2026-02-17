"""
Database models and configuration
"""
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://jarvis:jarvis_secure_password@localhost:5432/jarvis")

try:
    engine = create_engine(DATABASE_URL)
    # Test connection
    with engine.connect() as conn:
        pass
except Exception:
    print("PostgreSQL connection failed. Falling back to SQLite.")
    DATABASE_URL = "sqlite:///./backend/data/jarvis.db"
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ConversationHistory(Base):
    __tablename__ = "conversation_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True, default="default_user")
    query = Column(Text)
    response = Column(Text)
    workflow = Column(JSON)
    timestamp = Column(DateTime, default=datetime.utcnow)
    success = Column(Boolean, default=True)

class UserPreferences(Base):
    __tablename__ = "user_preferences"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, unique=True, index=True)
    preferences = Column(JSON)  # Flexible JSON storage
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class TaskHistory(Base):
    __tablename__ = "task_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True, default="default_user")
    task_type = Column(String)  # email, file, web, etc.
    task_details = Column(JSON)
    status = Column(String)  # success, failed, pending
    timestamp = Column(DateTime, default=datetime.utcnow)
    execution_time = Column(Integer)  # milliseconds

class APIUsage(Base):
    __tablename__ = "api_usage"
    
    id = Column(Integer, primary_key=True, index=True)
    service = Column(String, index=True)  # groq, openweather, github, etc.
    endpoint = Column(String)
    success = Column(Boolean)
    response_time = Column(Integer)  # milliseconds
    timestamp = Column(DateTime, default=datetime.utcnow)

# Create all tables
def init_db():
    Base.metadata.create_all(bind=engine)

# Dependency for FastAPI
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
