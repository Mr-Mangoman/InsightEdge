"""
Credit score model for storing historical scoring data.
"""
from datetime import datetime
from typing import List, Optional
from sqlalchemy import String, Float, DateTime, ForeignKey, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel


class CreditScore(BaseModel):
    """
    Stores credit scores and related metadata for entities.
    
    This model maintains historical credit scores with associated
    confidence levels, model versions, and feature information.
    """
    
    __tablename__ = "credit_scores"
    
    # Primary key - auto-incrementing ID
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Foreign key to entity
    entity_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("entities.entity_id", ondelete="CASCADE"),
        nullable=False,
        comment="Reference to the scored entity"
    )
    
    # Score data
    score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Credit score on 0-100 scale"
    )
    
    confidence: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Model confidence in the score (0-1)"
    )
    
    # Temporal information
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="When the score was calculated"
    )
    
    # Model metadata
    model_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Version of the model used for scoring"
    )
    
    features_used: Mapped[List[str]] = mapped_column(
        JSON,
        nullable=False,
        comment="List of features used in score calculation"
    )
    
    # Additional metadata
    data_sources: Mapped[Optional[List[str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="Data sources used for this score"
    )
    
    processing_time_ms: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Time taken to calculate score in milliseconds"
    )
    
    # Relationships
    entity: Mapped["Entity"] = relationship(
        "Entity",
        back_populates="credit_scores"
    )
    
    # Indexes for performance optimization
    __table_args__ = (
        Index("idx_credit_score_entity_timestamp", "entity_id", "timestamp"),
        Index("idx_credit_score_timestamp", "timestamp"),
        Index("idx_credit_score_entity_score", "entity_id", "score"),
        Index("idx_credit_score_model_version", "model_version"),
    )