"""
Event model for storing processed events from unstructured sources.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, DateTime, ForeignKey, Index, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel


class Event(BaseModel):
    """
    Stores processed events extracted from news, press releases, and other sources.
    
    Events represent significant occurrences that may impact creditworthiness,
    such as leadership changes, financial announcements, or operational updates.
    """
    
    __tablename__ = "events"
    
    # Primary key
    event_id: Mapped[str] = mapped_column(
        String(100),
        primary_key=True,
        comment="Unique identifier for the event"
    )
    
    # Foreign key to entity
    entity_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("entities.entity_id", ondelete="CASCADE"),
        nullable=False,
        comment="Reference to the affected entity"
    )
    
    # Event classification
    event_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Type of event (leadership_change, financial_event, etc.)"
    )
    
    # Event content
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Detailed description of the event"
    )
    
    title: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="Event title or headline"
    )
    
    # Impact scoring
    impact_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Quantified impact on creditworthiness (-1 to 1)"
    )
    
    sentiment: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Event sentiment (positive, negative, neutral)"
    )
    
    confidence: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Confidence in event classification (0-1)"
    )
    
    # Source information
    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Source of the event (news_api, sec_filing, etc.)"
    )
    
    source_url: Mapped[Optional[str]] = mapped_column(
        String(1000),
        nullable=True,
        comment="URL of the original source"
    )
    
    # Temporal information
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="When the event occurred"
    )
    
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="When the event was processed by the system"
    )
    
    # Additional metadata
    keywords: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="Comma-separated keywords extracted from event"
    )
    
    risk_factors: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
        comment="Comma-separated risk factors associated with event"
    )
    
    # Relationships
    entity: Mapped["Entity"] = relationship(
        "Entity",
        back_populates="events"
    )
    
    # Indexes for performance
    __table_args__ = (
        Index("idx_event_entity_timestamp", "entity_id", "timestamp"),
        Index("idx_event_type", "event_type"),
        Index("idx_event_sentiment", "sentiment"),
        Index("idx_event_impact_score", "impact_score"),
        Index("idx_event_processed_at", "processed_at"),
        Index("idx_event_source", "source"),
    )