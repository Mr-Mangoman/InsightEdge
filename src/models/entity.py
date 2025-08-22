"""
Entity model for companies and organizations.
"""
from typing import Optional, List
from sqlalchemy import String, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel


class Entity(BaseModel):
    """
    Represents a company or organization being scored.
    
    This model stores master data for entities including companies,
    organizations, or other entities that require credit scoring.
    """
    
    __tablename__ = "entities"
    
    # Primary identifier
    entity_id: Mapped[str] = mapped_column(
        String(50), 
        primary_key=True,
        comment="Unique identifier for the entity"
    )
    
    # Basic entity information
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Full legal name of the entity"
    )
    
    sector: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Industry sector classification"
    )
    
    ticker_symbol: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        comment="Stock ticker symbol if publicly traded"
    )
    
    # Additional entity metadata
    description: Mapped[Optional[str]] = mapped_column(
        String(1000),
        nullable=True,
        comment="Brief description of the entity"
    )
    
    country: Mapped[Optional[str]] = mapped_column(
        String(2),
        nullable=True,
        comment="ISO 2-letter country code"
    )
    
    # Relationships
    credit_scores: Mapped[List["CreditScore"]] = relationship(
        "CreditScore",
        back_populates="entity",
        cascade="all, delete-orphan"
    )
    
    events: Mapped[List["Event"]] = relationship(
        "Event",
        back_populates="entity",
        cascade="all, delete-orphan"
    )
    
    explanations: Mapped[List["Explanation"]] = relationship(
        "Explanation",
        back_populates="entity",
        cascade="all, delete-orphan"
    )
    
    # Indexes for performance
    __table_args__ = (
        Index("idx_entity_name", "name"),
        Index("idx_entity_sector", "sector"),
        Index("idx_entity_ticker", "ticker_symbol"),
    )