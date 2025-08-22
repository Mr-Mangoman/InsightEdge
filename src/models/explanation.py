"""
Explanation model for storing score explanations and feature contributions.
"""
from datetime import datetime
from typing import Dict, List, Optional
from sqlalchemy import String, Float, DateTime, ForeignKey, Index, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel


class Explanation(BaseModel):
    """
    Stores explanations for credit scores including feature contributions and summaries.
    
    This model provides transparency into scoring decisions by storing
    feature-level contributions, trend analysis, and plain-language explanations.
    """
    
    __tablename__ = "explanations"
    
    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Foreign key to entity
    entity_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("entities.entity_id", ondelete="CASCADE"),
        nullable=False,
        comment="Reference to the explained entity"
    )
    
    # Score information
    score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="The credit score being explained"
    )
    
    score_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="When the explained score was calculated"
    )
    
    # Feature contributions (SHAP values)
    feature_contributions: Mapped[Dict[str, float]] = mapped_column(
        JSON,
        nullable=False,
        comment="Feature names mapped to their contribution values"
    )
    
    # Top contributing factors
    top_positive_factors: Mapped[List[str]] = mapped_column(
        JSON,
        nullable=False,
        comment="Top factors positively impacting the score"
    )
    
    top_negative_factors: Mapped[List[str]] = mapped_column(
        JSON,
        nullable=False,
        comment="Top factors negatively impacting the score"
    )
    
    # Recent events impact
    recent_events_impact: Mapped[Optional[List[Dict]]] = mapped_column(
        JSON,
        nullable=True,
        comment="Recent events and their impact on the score"
    )
    
    # Trend analysis
    trend_analysis: Mapped[Optional[Dict]] = mapped_column(
        JSON,
        nullable=True,
        comment="Score trend analysis (7-day, 30-day changes)"
    )
    
    # Plain language explanation
    plain_language_summary: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Human-readable explanation of the score"
    )
    
    # Peer comparison data
    peer_comparison: Mapped[Optional[Dict]] = mapped_column(
        JSON,
        nullable=True,
        comment="Comparison with sector peers"
    )
    
    # Generation metadata
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="When the explanation was generated"
    )
    
    model_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Version of the explanation model used"
    )
    
    explanation_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="standard",
        comment="Type of explanation (standard, detailed, comparative)"
    )
    
    # Quality metrics
    confidence: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Confidence in the explanation quality (0-1)"
    )
    
    completeness_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Completeness of the explanation (0-1)"
    )
    
    # Relationships
    entity: Mapped["Entity"] = relationship(
        "Entity",
        back_populates="explanations"
    )
    
    # Indexes for performance
    __table_args__ = (
        Index("idx_explanation_entity_generated", "entity_id", "generated_at"),
        Index("idx_explanation_score_timestamp", "score_timestamp"),
        Index("idx_explanation_generated_at", "generated_at"),
        Index("idx_explanation_model_version", "model_version"),
        Index("idx_explanation_type", "explanation_type"),
    )