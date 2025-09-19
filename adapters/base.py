"""
Base adapter interface for document processing
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
import logging


@dataclass
class ExtractionResult:
    """Result from extraction operation"""
    field_name: str
    value: Any
    extracted: bool
    confidence: float
    method: str
    error: Optional[str] = None
    warning: Optional[str] = None


class BaseAdapter(ABC):
    """Abstract base class for all document adapters"""

    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    async def extract(
        self,
        content: bytes,
        fields: List[str],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, ExtractionResult]:
        """
        Extract specified fields from document content

        Args:
            content: Raw file content in bytes
            fields: List of field names to extract
            options: Optional extraction parameters

        Returns:
            Dictionary mapping field names to ExtractionResult objects
        """
        pass

    @abstractmethod
    def can_handle(self, file_type: str, content: bytes) -> bool:
        """
        Check if this adapter can handle the given file type

        Args:
            file_type: File extension or MIME type
            content: File content for additional checking

        Returns:
            True if adapter can process this file type
        """
        pass

    def calculate_confidence(
        self,
        value: Any,
        method: str,
        context: Optional[Dict[str, Any]] = None
    ) -> float:
        """
        Calculate confidence score for extracted value

        Args:
            value: Extracted value
            method: Extraction method used
            context: Additional context for confidence calculation

        Returns:
            Confidence score between 0.0 and 1.0
        """
        if value is None:
            return 0.0

        # Base confidence by method
        base_confidence = {
            'pattern_match': 0.85,
            'keyword_search': 0.70,
            'ai_extraction': 0.75,
            'direct_mapping': 0.95
        }.get(method, 0.50)

        # Adjust based on value characteristics
        if isinstance(value, str):
            if len(value) < 2:
                base_confidence *= 0.7  # Very short values less reliable
            elif len(value) > 500:
                base_confidence *= 0.9  # Very long values might be wrong

        # Cap confidence at 0.95
        return min(0.95, base_confidence)

    def format_result(
        self,
        field_name: str,
        value: Any,
        method: str,
        error: Optional[str] = None
    ) -> ExtractionResult:
        """
        Format extraction result with metadata

        Args:
            field_name: Name of the field
            value: Extracted value (None if failed)
            method: Method used for extraction
            error: Error message if extraction failed

        Returns:
            Formatted ExtractionResult object
        """
        extracted = value is not None and error is None
        confidence = self.calculate_confidence(value, method) if extracted else 0.0

        # Add warning for low confidence
        warning = None
        if extracted and confidence < 0.5:
            warning = "Low confidence extraction, please verify"

        return ExtractionResult(
            field_name=field_name,
            value=value,
            extracted=extracted,
            confidence=confidence,
            method=method,
            error=error,
            warning=warning
        )