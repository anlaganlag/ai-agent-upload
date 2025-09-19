"""
Pydantic models for API requests and responses
"""
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class ExtractionRequest(BaseModel):
    """Request model for document extraction"""
    fields: List[str] = Field(
        ...,
        description="List of field names to extract",
        example=["invoice_number", "total_amount", "date"]
    )
    processing_level: str = Field(
        default="auto",
        description="Processing level: auto, text, or vision",
        pattern="^(auto|text|vision)$"
    )
    options: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional extraction options",
        example={"document_hint": "invoice"}
    )


class FieldResult(BaseModel):
    """Result for a single field extraction"""
    value: Any = Field(None, description="Extracted value")
    extracted: bool = Field(..., description="Whether extraction was successful")
    confidence: float = Field(..., description="Confidence score (0.0 to 1.0)")
    method: Optional[str] = Field(None, description="Extraction method used")
    error: Optional[str] = Field(None, description="Error message if extraction failed")
    warning: Optional[str] = Field(None, description="Warning message if any")


class ExtractionSummary(BaseModel):
    """Summary statistics for extraction"""
    total_fields: int = Field(..., description="Total number of fields requested")
    extracted_fields: int = Field(..., description="Number of successfully extracted fields")
    extraction_rate: float = Field(..., description="Extraction success rate")
    avg_confidence: float = Field(..., description="Average confidence score")


class ExtractionMetadata(BaseModel):
    """Metadata about the extraction process"""
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")
    methods_used: List[str] = Field(..., description="Extraction methods used")
    file_info: Dict[str, Any] = Field(..., description="Information about the processed file")
    fallback_triggered: bool = Field(
        default=False,
        description="Whether fallback processing was triggered"
    )
    error: Optional[str] = Field(None, description="Error message if processing failed")


class ExtractionResponse(BaseModel):
    """Response model for document extraction"""
    success: bool = Field(..., description="Whether extraction was successful")
    fields: Dict[str, FieldResult] = Field(
        ...,
        description="Extraction results for each field"
    )
    summary: ExtractionSummary = Field(..., description="Summary statistics")
    metadata: ExtractionMetadata = Field(..., description="Processing metadata")
    errors: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="List of errors encountered"
    )


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    openai_configured: bool = Field(..., description="Whether OpenAI API is configured")