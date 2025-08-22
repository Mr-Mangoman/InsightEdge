"""
Data Models and Database Schema

This module contains all SQLAlchemy models for the InsightEdge platform,
including entities, credit scores, events, and explanations.
"""

from .base import Base, BaseModel, TimestampMixin
from .entity import Entity
from .credit_score import CreditScore
from .event import Event
from .explanation import Explanation
from .database import DatabaseManager, DatabaseConfig, db_manager, get_db_session, get_async_db_session
from .init_db import DatabaseInitializer, init_database

__all__ = [
    # Base classes
    "Base",
    "BaseModel", 
    "TimestampMixin",
    
    # Models
    "Entity",
    "CreditScore",
    "Event", 
    "Explanation",
    
    # Database utilities
    "DatabaseManager",
    "DatabaseConfig",
    "db_manager",
    "get_db_session",
    "get_async_db_session",
    
    # Initialization
    "DatabaseInitializer",
    "init_database"
]