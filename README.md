# Document Extractor Service

A lightweight, production-ready microservice for extracting structured data from various document formats including PDF, Excel, CSV, and images.

## Features

- 📄 **Multi-format Support**: PDF, Excel (XLSX/XLS), CSV, Images (JPG/PNG/GIF)
- 🤖 **Dual Processing Modes**:
  - Text extraction using pdfplumber and pandas
  - Vision-based extraction using GPT-4 Vision API
- ⚡ **Automatic Fallback**: Intelligently switches between text and vision methods
- 📊 **Field-level Results**: Detailed extraction results with confidence scores
- 🔄 **RESTful API**: Simple HTTP endpoints with FastAPI
- 🐳 **Docker Ready**: Containerized deployment with Docker Compose

## Quick Start

### Prerequisites

- Python 3.9+
- OpenAI API key (for Vision processing)

### Installation

1. Clone the repository and navigate to the project:
```bash
cd document_extractor
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and configure:
```bash
cp .env.example .env
# Edit .env with your OpenAI API key
```

### Running the Service

#### Local Development

```bash
# Using uvicorn directly
uvicorn api.main:app --reload

# Or using the module
python -m api.main
```

The service will be available at `http://localhost:8000`

#### Using Docker

```bash
# Build and run with docker-compose
docker-compose up --build

# Or build manually
docker build -t document-extractor .
docker run -p 8000:8000 --env-file .env document-extractor
```

## API Usage

### Extract Data from Document

**Endpoint**: `POST /extract`

**Parameters**:
- `file`: Document file (multipart/form-data)
- `fields`: Comma-separated list of fields to extract
- `processing_level`: `auto`, `text`, or `vision` (default: `auto`)
- `document_hint`: Optional hint about document type (e.g., "invoice")

**Example using cURL**:

```bash
curl -X POST "http://localhost:8000/extract" \
  -F "file=@invoice.pdf" \
  -F "fields=invoice_number,total_amount,date" \
  -F "processing_level=auto" \
  -F "document_hint=invoice"
```

**Example using Python**:

```python
import requests

url = "http://localhost:8000/extract"
files = {'file': open('invoice.pdf', 'rb')}
data = {
    'fields': 'invoice_number,total_amount,date',
    'processing_level': 'auto',
    'document_hint': 'invoice'
}

response = requests.post(url, files=files, data=data)
result = response.json()

print(f"Success: {result['success']}")
for field, data in result['fields'].items():
    print(f"{field}: {data['value']} (confidence: {data['confidence']})")
```

### Response Format

```json
{
  "success": true,
  "fields": {
    "invoice_number": {
      "value": "INV-2024-001",
      "extracted": true,
      "confidence": 0.92,
      "method": "text_extraction",
      "error": null,
      "warning": null
    },
    "total_amount": {
      "value": 1234.56,
      "extracted": true,
      "confidence": 0.85,
      "method": "pattern_match",
      "error": null,
      "warning": null
    }
  },
  "summary": {
    "total_fields": 3,
    "extracted_fields": 2,
    "extraction_rate": 0.67,
    "avg_confidence": 0.88
  },
  "metadata": {
    "processing_time_ms": 1234.5,
    "methods_used": ["text_extraction"],
    "file_info": {
      "filename": "invoice.pdf",
      "file_type": "pdf",
      "size_bytes": 245678
    },
    "fallback_triggered": false
  }
}
```

## Processing Levels

- **`auto`** (default): Tries text extraction first, falls back to Vision API if needed
- **`text`**: Uses only text-based extraction (fast, low cost)
- **`vision`**: Uses only GPT-4 Vision API (handles images and complex layouts)

## Supported Fields

Common fields that work well:
- `invoice_number`, `bill_number`
- `total_amount`, `subtotal`, `tax_amount`
- `date`, `due_date`, `invoice_date`
- `email`, `phone`
- `customer_name`, `vendor_name`
- `address`
- Custom fields based on your documents

## Testing

Run the example test script:

```bash
cd examples
python test_extraction.py
```

## Configuration

Environment variables (see `.env.example`):

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key for Vision processing | Required |
| `OPENAI_MODEL` | GPT model to use | `gpt-4-vision-preview` |
| `MAX_FILE_SIZE_MB` | Maximum file size in MB | `10` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `HOST` | API host | `0.0.0.0` |
| `PORT` | API port | `8000` |

## Architecture

```
document_extractor/
├── adapters/           # Processing adapters
│   ├── base.py        # Base adapter interface
│   ├── text_adapter.py # Text extraction (PDF/Excel/CSV)
│   └── vision_adapter.py # GPT-4 Vision processing
├── core/              # Core business logic
│   └── processor.py   # Main orchestrator
├── api/               # FastAPI application
│   ├── main.py       # API endpoints
│   └── models.py     # Pydantic models
└── config/           # Configuration
    └── settings.py   # Settings management
```

## Performance Considerations

- **Text extraction**: ~100-500ms for most documents
- **Vision API**: 2-5 seconds depending on document complexity
- **Auto mode**: Optimizes for speed, only uses Vision when necessary
- **Caching**: Consider implementing Redis cache for repeated extractions

## Limitations

- Maximum file size: 10MB (configurable)
- Vision API requires internet connection
- Excel formulas are evaluated, not preserved
- Complex table structures may require Vision processing

## Troubleshooting

### "Field not found" errors
- Check if the field name matches the document content
- Try using Vision mode for complex layouts
- Verify the document is not corrupted

### Low confidence scores
- Indicates uncertain extraction
- Review the extracted value manually
- Consider using Vision mode for better accuracy

### API Key errors
- Ensure `OPENAI_API_KEY` is set in environment
- Verify the API key is valid and has access to GPT-4 Vision

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

MIT License - See LICENSE file for details

## Support

For issues and questions:
- Create an issue on GitHub
- Check existing issues for solutions
- Review the API documentation at `/docs` when running