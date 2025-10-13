"""
FastAPI application for document extraction service
"""
import os
import logging
import time
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
import uvicorn



from .models import (
    ExtractionRequest,
    ExtractionResponse,
    HealthResponse,
    FieldResult,
    ExtractionSummary,
    ExtractionMetadata
)
from core.processor import DocumentProcessor
from config.settings import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Starting Document Extractor Service")
    yield
    logger.info("Shutting down Document Extractor Service")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Lightweight document extraction microservice supporting PDF, Excel, CSV, and images",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure based on your needs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize processor
processor = DocumentProcessor()


@app.get("/", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        openai_configured=bool(settings.openai_api_key)
    )


@app.post("/extract", response_model=ExtractionResponse)
async def extract_document(
    file: UploadFile = File(..., description="Document file to process"),
    fields: Optional[str] = Form(None, description="Comma-separated list of fields to extract (use 'auto' or leave empty for auto-detection)"),
    processing_level: str = Form("auto", description="Processing level: auto, text, or vision"),
    document_hint: Optional[str] = Form(None, description="Document type hint (e.g., invoice, receipt)")
):
    """
    Extract structured data from uploaded document

    - **file**: Document file (PDF, Excel, CSV, or image)
    - **fields**: Comma-separated list of fields to extract, or 'auto' for automatic detection
    - **processing_level**: Processing strategy (auto/text/vision)
    - **document_hint**: Optional hint about document type
    """
    file_content = await file.read()

    # Validate file size
    if len(file_content) > settings.max_file_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"File size exceeds maximum of {settings.max_file_size_mb}MB"
        )

    # Parse fields
    field_list = [f.strip() for f in fields.split(',') if f.strip()] if fields else ['auto']
    if not field_list or 'auto' in field_list:
        field_list = ['auto']

    # Validate processing level
    if processing_level not in ["auto", "text", "vision"]:
        raise HTTPException(status_code=400, detail="Processing level must be: auto, text, or vision")

    # Build options
    options = {'auto_detect': 'auto' in field_list}
    if document_hint:
        options['document_hint'] = document_hint

    try:
        result = await processor.extract(
            file_content=file_content,
            filename=file.filename,
            fields=field_list,
            processing_level=processing_level,
            options=options
        )

        return ExtractionResponse(
            success=result.success,
            fields={k: FieldResult(**v) for k, v in result.fields.items()},
            summary=ExtractionSummary(**result.summary),
            metadata=ExtractionMetadata(**result.metadata),
            errors=result.errors
        )

    except Exception as e:
        logger.error(f"Extraction failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")


@app.post("/extract/auto", response_model=ExtractionResponse)
async def extract_document_auto(
    file: UploadFile = File(..., description="Document file to process"),
):
    """
    Automatically detect document type and extract relevant fields

    This endpoint automatically:
    1. Detects the document type (IBAN, invoice, bank statement, receipt, etc.)
    2. Extracts fields appropriate for that document type
    3. Returns structured data based on the document type

    - **file**: Document file to analyze (PDF, Excel, CSV, or image)
    """
    file_content = await file.read()

    # Validate file size
    if len(file_content) > settings.max_file_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"File size exceeds maximum of {settings.max_file_size_mb}MB"
        )

    try:
        result = await processor.extract(
            file_content=file_content,
            filename=file.filename,
            fields=['auto'],
            processing_level='auto',
            options={'auto_detect': True}
        )

        return ExtractionResponse(
            success=result.success,
            fields={k: FieldResult(**v) for k, v in result.fields.items()},
            summary=ExtractionSummary(**result.summary),
            metadata=ExtractionMetadata(**result.metadata),
            errors=result.errors
        )

    except Exception as e:
        logger.error(f"Auto extraction failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Auto extraction failed: {str(e)}")


@app.post("/analyze/image")
async def analyze_image_intent(
    file: UploadFile = File(..., description="Image file to analyze"),
    language: str = Form("en", description="Language for recommendation (en, zh, ar)")
):
    """
    Analyze image and provide product recommendations

    This endpoint:
    1. Identifies what's in the image (house, car, etc.)
    2. Provides relevant financial product recommendations
    3. Supports multiple languages (English, Chinese, Arabic)

    - **file**: Image file (JPG, PNG, etc.)
    - **language**: Language code for recommendations
    """
    # Validate file type
    if not file.filename.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp')):
        raise HTTPException(
            status_code=400,
            detail="Please upload an image file (JPG, PNG, GIF, or WebP)"
        )

    # Validate file size
    max_size = settings.max_file_size_mb * 1024 * 1024
    file_content = await file.read()

    if len(file_content) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File size exceeds maximum of {settings.max_file_size_mb}MB"
        )

    try:
        # Use image intent adapter
        from adapters.image_intent_adapter import ImageIntentAdapter
        intent_adapter = ImageIntentAdapter()

        # Analyze image
        result = await intent_adapter.recognize_and_recommend(
            image_content=file_content,
            language=language
        )

        return {
            "success": result["success"],
            "category": result["category"],
            "recommendation": result["recommendation"],
            "confidence": result["confidence"],
            "related_products": result["products"],
            "language": result["language"]
        }

    except Exception as e:
        logger.error(f"Image analysis failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Image analysis failed: {str(e)}"
        )


@app.get("/supported-types")
async def get_supported_types():
    """Get list of supported file types"""
    return {
        "supported_types": {
            "pdf": {
                "extensions": [".pdf"],
                "methods": ["text", "vision"]
            },
            "excel": {
                "extensions": [".xlsx", ".xls"],
                "methods": ["text", "vision"]
            },
            "csv": {
                "extensions": [".csv"],
                "methods": ["text"]
            },
            "image": {
                "extensions": [".jpg", ".jpeg", ".png", ".gif"],
                "methods": ["vision"]
            }
        },
        "processing_levels": ["auto", "text", "vision"],
        "common_fields": [
            "invoice_number",
            "total_amount",
            "date",
            "email",
            "phone",
            "address",
            "customer_name",
            "vendor_name",
            "description",
            "quantity",
            "unit_price",
            "tax_amount",
            "subtotal"
        ]
    }


def main():
    """Run the application"""
    uvicorn.run(
        "api.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )


if __name__ == "__main__":
    main()