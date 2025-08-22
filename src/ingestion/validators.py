"""
Data validation utilities for ingestion framework.
"""

import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlparse

from pydantic import BaseModel, ValidationError

from .base import ValidationResult


class EntityValidator:
    """Validator for entity-related data."""
    
    @staticmethod
    def validate_entity_id(entity_id: str) -> ValidationResult:
        """Validate entity identifier format."""
        errors = []
        warnings = []
        
        if not entity_id:
            errors.append("Entity ID cannot be empty")
        elif len(entity_id) > 50:
            errors.append("Entity ID cannot exceed 50 characters")
        elif not re.match(r'^[A-Z0-9_-]+$', entity_id):
            errors.append("Entity ID must contain only uppercase letters, numbers, underscores, and hyphens")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data={'entity_id': entity_id}
        )
    
    @staticmethod
    def validate_ticker_symbol(ticker: Optional[str]) -> ValidationResult:
        """Validate stock ticker symbol format."""
        errors = []
        warnings = []
        
        if ticker is not None:
            if not isinstance(ticker, str):
                errors.append("Ticker symbol must be a string")
            elif len(ticker) > 10:
                errors.append("Ticker symbol cannot exceed 10 characters")
            elif not re.match(r'^[A-Z]+$', ticker.upper()):
                errors.append("Ticker symbol must contain only letters")
            else:
                ticker = ticker.upper()
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data={'ticker_symbol': ticker}
        )


class FinancialDataValidator:
    """Validator for financial data."""
    
    @staticmethod
    def validate_financial_metrics(data: Dict[str, Any]) -> ValidationResult:
        """Validate financial metrics data."""
        errors = []
        warnings = []
        
        # Define expected numeric fields and their reasonable ranges
        numeric_fields = {
            'revenue': (0, float('inf')),
            'net_income': (float('-inf'), float('inf')),
            'total_assets': (0, float('inf')),
            'total_liabilities': (0, float('inf')),
            'shareholders_equity': (float('-inf'), float('inf')),
            'debt_to_equity_ratio': (0, 100),
            'current_ratio': (0, 50),
            'roa': (-1, 1),
            'roe': (-5, 5)
        }
        
        for field, (min_val, max_val) in numeric_fields.items():
            if field in data:
                value = data[field]
                
                # Check if value can be converted to float
                try:
                    numeric_value = float(value) if value is not None else None
                    
                    if numeric_value is not None:
                        if numeric_value < min_val or numeric_value > max_val:
                            if min_val == float('-inf'):
                                warnings.append(f"Field '{field}' value {numeric_value} exceeds maximum {max_val}")
                            elif max_val == float('inf'):
                                warnings.append(f"Field '{field}' value {numeric_value} is below minimum {min_val}")
                            else:
                                warnings.append(f"Field '{field}' value {numeric_value} is outside expected range [{min_val}, {max_val}]")
                        
                        data[field] = numeric_value
                    
                except (ValueError, TypeError):
                    errors.append(f"Field '{field}' must be numeric, got {type(value).__name__}")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=data
        )
    
    @staticmethod
    def validate_stock_price_data(data: Dict[str, Any]) -> ValidationResult:
        """Validate stock price data."""
        errors = []
        warnings = []
        
        required_fields = ['open', 'high', 'low', 'close', 'volume']
        price_fields = ['open', 'high', 'low', 'close']
        
        # Check required fields
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")
        
        # Validate price fields
        for field in price_fields:
            if field in data:
                try:
                    price = float(data[field])
                    if price <= 0:
                        errors.append(f"Price field '{field}' must be positive, got {price}")
                    elif price > 100000:  # Sanity check for extremely high prices
                        warnings.append(f"Price field '{field}' seems unusually high: {price}")
                    data[field] = price
                except (ValueError, TypeError):
                    errors.append(f"Price field '{field}' must be numeric")
        
        # Validate volume
        if 'volume' in data:
            try:
                volume = int(data['volume'])
                if volume < 0:
                    errors.append(f"Volume must be non-negative, got {volume}")
                data['volume'] = volume
            except (ValueError, TypeError):
                errors.append("Volume must be an integer")
        
        # Validate price relationships
        if all(field in data for field in price_fields):
            try:
                high, low, open_price, close = data['high'], data['low'], data['open'], data['close']
                
                if high < low:
                    errors.append(f"High price ({high}) cannot be less than low price ({low})")
                
                if open_price < low or open_price > high:
                    warnings.append(f"Open price ({open_price}) is outside high-low range [{low}, {high}]")
                
                if close < low or close > high:
                    warnings.append(f"Close price ({close}) is outside high-low range [{low}, {high}]")
                    
            except (TypeError, KeyError):
                pass  # Skip validation if conversion failed
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=data
        )


class EventDataValidator:
    """Validator for event data."""
    
    @staticmethod
    def validate_event_data(data: Dict[str, Any]) -> ValidationResult:
        """Validate event data structure."""
        errors = []
        warnings = []
        
        required_fields = ['event_id', 'entity_id', 'event_type', 'description', 'timestamp']
        
        # Check required fields
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")
        
        # Validate event_id
        if 'event_id' in data:
            event_id = data['event_id']
            if not isinstance(event_id, str) or not event_id.strip():
                errors.append("Event ID must be a non-empty string")
            elif len(event_id) > 100:
                errors.append("Event ID cannot exceed 100 characters")
        
        # Validate event_type
        valid_event_types = [
            'leadership_change', 'financial_event', 'operational_event',
            'regulatory_event', 'market_event', 'merger_acquisition',
            'earnings_announcement', 'product_launch', 'legal_issue'
        ]
        
        if 'event_type' in data:
            event_type = data['event_type']
            if event_type not in valid_event_types:
                warnings.append(f"Event type '{event_type}' is not in standard list: {valid_event_types}")
        
        # Validate impact_score
        if 'impact_score' in data:
            try:
                impact_score = float(data['impact_score'])
                if impact_score < -1 or impact_score > 1:
                    errors.append("Impact score must be between -1 and 1")
                data['impact_score'] = impact_score
            except (ValueError, TypeError):
                errors.append("Impact score must be numeric")
        
        # Validate sentiment
        if 'sentiment' in data:
            sentiment = data['sentiment'].lower() if isinstance(data['sentiment'], str) else data['sentiment']
            if sentiment not in ['positive', 'negative', 'neutral']:
                errors.append("Sentiment must be 'positive', 'negative', or 'neutral'")
            data['sentiment'] = sentiment
        
        # Validate confidence
        if 'confidence' in data:
            try:
                confidence = float(data['confidence'])
                if confidence < 0 or confidence > 1:
                    errors.append("Confidence must be between 0 and 1")
                data['confidence'] = confidence
            except (ValueError, TypeError):
                errors.append("Confidence must be numeric")
        
        # Validate timestamp
        if 'timestamp' in data:
            timestamp = data['timestamp']
            if isinstance(timestamp, str):
                try:
                    # Try to parse ISO format timestamp
                    parsed_timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    data['timestamp'] = parsed_timestamp
                except ValueError:
                    errors.append(f"Invalid timestamp format: {timestamp}")
            elif not isinstance(timestamp, datetime):
                errors.append("Timestamp must be a datetime object or ISO format string")
        
        # Validate URL if present
        if 'source_url' in data and data['source_url']:
            url = data['source_url']
            try:
                parsed_url = urlparse(url)
                if not parsed_url.scheme or not parsed_url.netloc:
                    errors.append(f"Invalid URL format: {url}")
            except Exception:
                errors.append(f"Invalid URL: {url}")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=data
        )


class SECDataValidator:
    """Validator for SEC EDGAR data."""
    
    @staticmethod
    def validate_sec_filing(data: Dict[str, Any]) -> ValidationResult:
        """Validate SEC filing data."""
        errors = []
        warnings = []
        
        required_fields = ['cik', 'form_type', 'filing_date', 'accession_number']
        
        # Check required fields
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")
        
        # Validate CIK (Central Index Key)
        if 'cik' in data:
            cik = str(data['cik']).zfill(10)  # Pad with zeros to 10 digits
            if not re.match(r'^\d{10}$', cik):
                errors.append("CIK must be a 10-digit number")
            data['cik'] = cik
        
        # Validate form type
        if 'form_type' in data:
            form_type = data['form_type'].upper()
            valid_forms = ['10-K', '10-Q', '8-K', '10-K/A', '10-Q/A', '8-K/A']
            if form_type not in valid_forms:
                warnings.append(f"Form type '{form_type}' is not commonly tracked")
            data['form_type'] = form_type
        
        # Validate accession number
        if 'accession_number' in data:
            accession = data['accession_number']
            if not re.match(r'^\d{10}-\d{2}-\d{6}$', accession):
                errors.append("Accession number must be in format XXXXXXXXXX-XX-XXXXXX")
        
        # Validate filing date
        if 'filing_date' in data:
            filing_date = data['filing_date']
            if isinstance(filing_date, str):
                try:
                    parsed_date = datetime.strptime(filing_date, '%Y-%m-%d')
                    data['filing_date'] = parsed_date.date()
                except ValueError:
                    errors.append(f"Invalid filing date format: {filing_date}")
            elif not hasattr(filing_date, 'year'):
                errors.append("Filing date must be a date object or YYYY-MM-DD string")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=data
        )


class DataSanitizer:
    """Utility class for data sanitization."""
    
    @staticmethod
    def sanitize_text(text: str, max_length: Optional[int] = None) -> str:
        """Sanitize text input by removing harmful characters and normalizing."""
        if not isinstance(text, str):
            return str(text)
        
        # Remove control characters except newlines and tabs
        sanitized = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)
        
        # Normalize whitespace
        sanitized = re.sub(r'\s+', ' ', sanitized).strip()
        
        # Truncate if max_length specified
        if max_length and len(sanitized) > max_length:
            sanitized = sanitized[:max_length].rstrip()
        
        return sanitized
    
    @staticmethod
    def sanitize_numeric(value: Any, default: Optional[float] = None) -> Optional[float]:
        """Sanitize numeric input."""
        if value is None:
            return default
        
        try:
            # Handle string representations
            if isinstance(value, str):
                # Remove common formatting characters
                cleaned = re.sub(r'[,$%]', '', value.strip())
                
                # Handle percentage values
                if '%' in value:
                    return float(cleaned) / 100
                
                return float(cleaned)
            
            return float(value)
        
        except (ValueError, TypeError):
            return default
    
    @staticmethod
    def sanitize_url(url: str) -> Optional[str]:
        """Sanitize and validate URL."""
        if not url or not isinstance(url, str):
            return None
        
        url = url.strip()
        
        # Add protocol if missing
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        # Validate URL structure
        try:
            parsed = urlparse(url)
            if parsed.scheme and parsed.netloc and '.' in parsed.netloc:
                return url
        except Exception:
            pass
        
        return None