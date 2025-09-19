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
    document_hint: Optional[str] = Form(None, description="Document type hint (e.g., invoice, receipt)"),
    auto_detect: bool = Form(False, description="Enable automatic document type detection and field extraction")
):
    """
    Extract structured data from uploaded document

    - **file**: Document file (PDF, Excel, CSV, or image)
    - **fields**: Comma-separated list of fields to extract, or 'auto' for automatic detection
    - **processing_level**: Processing strategy (auto/text/vision)
    - **document_hint**: Optional hint about document type
    - **auto_detect**: Enable automatic document type detection
    """
    # Validate file size
    max_size = settings.max_file_size_mb * 1024 * 1024
    file_content = await file.read()

    if len(file_content) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File size exceeds maximum of {settings.max_file_size_mb}MB"
        )

    # Parse fields - support auto mode
    if fields:
        field_list = [f.strip() for f in fields.split(',') if f.strip()]
    else:
        field_list = []

    # Enable auto mode if no fields specified, 'auto' is in fields, or auto_detect is True
    if not field_list or 'auto' in field_list or auto_detect:
        field_list = ['auto']  # Trigger auto mode in processor

    # Validate processing level
    if processing_level not in ["auto", "text", "vision"]:
        raise HTTPException(
            status_code=400,
            detail="Processing level must be one of: auto, text, vision"
        )

    # Build options
    options = {}
    if document_hint:
        options['document_hint'] = document_hint
    if auto_detect or 'auto' in field_list:
        options['auto_detect'] = True

    try:
        # Process the document
        result = await processor.extract(
            file_content=file_content,
            filename=file.filename,
            fields=field_list,
            processing_level=processing_level,
            options=options
        )

        # Convert to response model
        fields_dict = {}
        for field_name, field_data in result.fields.items():
            fields_dict[field_name] = FieldResult(**field_data)

        response = ExtractionResponse(
            success=result.success,
            fields=fields_dict,
            summary=ExtractionSummary(**result.summary),
            metadata=ExtractionMetadata(**result.metadata),
            errors=result.errors
        )

        return response

    except Exception as e:
        logger.error(f"Extraction failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Extraction failed: {str(e)}"
        )


@app.post("/extract/json")
async def extract_document_json(
    file: UploadFile = File(..., description="Document file to process"),
    request: ExtractionRequest = ...,
):
    """
    Extract structured data with JSON request body

    Alternative endpoint that accepts extraction parameters as JSON
    """
    # Validate file size
    max_size = settings.max_file_size_mb * 1024 * 1024
    file_content = await file.read()

    if len(file_content) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File size exceeds maximum of {settings.max_file_size_mb}MB"
        )

    try:
        # Process the document
        result = await processor.extract(
            file_content=file_content,
            filename=file.filename,
            fields=request.fields,
            processing_level=request.processing_level,
            options=request.options
        )

        # Convert to response model
        fields_dict = {}
        for field_name, field_data in result.fields.items():
            fields_dict[field_name] = FieldResult(**field_data)

        response = ExtractionResponse(
            success=result.success,
            fields=fields_dict,
            summary=ExtractionSummary(**result.summary),
            metadata=ExtractionMetadata(**result.metadata),
            errors=result.errors
        )

        return response

    except Exception as e:
        logger.error(f"Extraction failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Extraction failed: {str(e)}"
        )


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
    # Validate file size
    max_size = settings.max_file_size_mb * 1024 * 1024
    file_content = await file.read()

    if len(file_content) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File size exceeds maximum of {settings.max_file_size_mb}MB"
        )

    try:
        # Detect file type
        file_type = processor._detect_file_type(file.filename)

        # For PDF/text files, extract and detect fields directly
        if file_type in ['pdf', 'excel', 'csv']:
            # Extract text content
            text_content = await processor._extract_text_content(file_content, file_type, {})

            # Check if document contains Arabic text
            arabic_chars = 'ابتثجحخدذرزسشصضطظعغفقكلمنهويءآأؤإئةى'
            contains_arabic = any(char in text_content for char in arabic_chars)

            if contains_arabic:
                # Use multilingual adapter for Arabic documents (lightweight solution)
                logger.info("Detected Arabic document, using multilingual text extraction")

                # Detect appropriate fields based on content
                detected_fields = processor._detect_fields_from_text(text_content)

                # Use multilingual extraction
                from adapters.multilingual_adapter import MultilingualAdapter
                multilingual = MultilingualAdapter()

                # Extract using multilingual adapter
                # Convert text to bytes for the adapter
                text_bytes = text_content.encode('utf-8')
                start_time = time.time()
                ml_results = await multilingual.extract(text_bytes, detected_fields, {})
                processing_time = time.time() - start_time

                # Build processing result
                result = processor._build_result(
                    results=ml_results,
                    fields=detected_fields,
                    methods_used=['multilingual_extraction'],
                    processing_time=processing_time,
                    file_info={
                        'filename': file.filename,
                        'file_type': file_type,
                        'size_bytes': len(file_content)
                    }
                )
            else:
                # Detect appropriate fields based on content
                detected_fields = processor._detect_fields_from_text(text_content)

                logger.info(f"Auto-detected fields for {file_type}: {detected_fields}")

                # Process with detected fields
                result = await processor.extract(
                    file_content=file_content,
                    filename=file.filename,
                    fields=detected_fields,  # Use detected fields instead of 'auto'
                    processing_level='text',  # Use text extraction
                    options={'document_type': 'auto_detected'}
                )
        else:
            # For images, use vision API with auto detection
            result = await processor.extract(
                file_content=file_content,
                filename=file.filename,
                fields=['auto'],
                processing_level='vision',
                options={'auto_detect': True}
            )

        # Convert to response model
        fields_dict = {}
        for field_name, field_data in result.fields.items():
            fields_dict[field_name] = FieldResult(**field_data)

        # Add detected document type to metadata if available
        if result.metadata.get('detected_document_type'):
            result.metadata['document_type'] = result.metadata.pop('detected_document_type', None)

        response = ExtractionResponse(
            success=result.success,
            fields=fields_dict,
            summary=ExtractionSummary(**result.summary),
            metadata=ExtractionMetadata(**result.metadata),
            errors=result.errors
        )

        return response

    except Exception as e:
        logger.error(f"Auto extraction failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Auto extraction failed: {str(e)}"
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