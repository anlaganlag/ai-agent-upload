# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Running the Service
```bash
# Local development
python -m uvicorn api.main:app --reload
# or
python -m api.main

# Using the run script (checks dependencies)
./run.sh

# Docker deployment
docker-compose up --build
```

### Testing
```bash
# Run test scripts
python examples/test_extraction.py
python test_bank_statement.py
python test_multilingual.py
```

### Dependencies
```bash
pip install -r requirements.txt
```

## Architecture Overview

This is a document extraction microservice that processes PDFs, Excel files, CSVs, and images to extract structured data. It uses a dual-processing approach:

1. **Text Extraction** (`adapters/text_adapter.py`): Uses pdfplumber/pandas for fast text-based extraction
2. **Vision Processing** (`adapters/vision_adapter.py`): Falls back to GPT-4 Vision API for complex layouts
3. **Multilingual Support** (`adapters/multilingual_adapter.py`): Handles Arabic and other languages, including table extraction from bank statements

The `core/processor.py` orchestrates extraction using these adapters based on document type and processing level (auto/text/vision).

## Key API Endpoints

- `POST /extract` - Main extraction endpoint with field specification
- `POST /extract/auto` - Automatic document type detection and field extraction
- `POST /analyze/image` - Image analysis for product recommendations

## Environment Configuration

Requires `.env` file with:
- `OPENAI_API_KEY` - Required for Vision API processing
- `OPENAI_MODEL` - Default: gpt-4-vision-preview
- `MAX_FILE_SIZE_MB` - Default: 10
- `LOG_LEVEL` - Default: INFO
- `HOST` - Default: 0.0.0.0
- `PORT` - Default: 8000

## Document Type Detection

The system automatically detects and extracts appropriate fields for:
- Bank statements (transactions, balances, account numbers)
- IBAN documents (IBAN, SWIFT codes, bank details)
- Invoices (invoice number, amounts, dates)
- Receipts (receipt number, payment method, amounts)

Detection logic is in `core/processor.py::_detect_fields_from_text()`