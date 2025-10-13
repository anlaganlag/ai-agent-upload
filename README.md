# Document Extractor Service

A lightweight, production-ready microservice for extracting structured data from documents (PDF, Excel, CSV, images).

## ✨ Features

- 📄 **Multi-format Support**: PDF, Excel, CSV, Images
- 🤖 **Dual Processing**: Fast text extraction + AI vision fallback
- 🌍 **Multilingual**: Arabic, English, Chinese, French support
- 🏦 **Bank Statement Extraction**: Specialized IBAN, SWIFT, transaction extraction
- ⚡ **Auto-detection**: Intelligent document type recognition
- 🔄 **RESTful API**: Simple FastAPI endpoints
- 🐳 **Docker Ready**: Production deployment support

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- OpenAI API key (for Vision processing)

### Installation

```bash
# Clone and navigate to directory
cd document_extractor

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your OPENAI_API_KEY
```

### Running

```bash
# Development
uvicorn api.main:app --reload

# Production
python -m api.main

# Docker
docker-compose up --build
```

Service runs at `http://localhost:8000` (API docs at `/docs`)

## 📖 API Usage

### 1. Automatic Extraction (Recommended)

Automatically detects document type and extracts relevant fields:

```bash
curl -X POST "http://localhost:8000/extract/auto" \
  -F "file=@document.pdf"
```

### 2. Specific Field Extraction

Extract specific fields from any document:

```bash
curl -X POST "http://localhost:8000/extract" \
  -F "file=@invoice.pdf" \
  -F "fields=invoice_number,total_amount,date" \
  -F "processing_level=auto"
```

### 3. Python Example

```python
import requests

# Auto-extraction
with open('bank_statement.pdf', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/extract/auto',
        files={'file': f}
    )

result = response.json()
print(f"Extracted {result['summary']['extracted_fields']} fields")
for field, data in result['fields'].items():
    print(f"{field}: {data['value']}")
```

## 📊 Response Format

```json
{
  "success": true,
  "fields": {
    "invoice_number": {
      "value": "INV-2024-001",
      "extracted": true,
      "confidence": 0.92,
      "method": "text_extraction"
    }
  },
  "summary": {
    "total_fields": 3,
    "extracted_fields": 2,
    "extraction_rate": 0.67,
    "avg_confidence": 0.88
  },
  "metadata": {
    "processing_time_ms": 234.5,
    "methods_used": ["text_extraction"],
    "file_info": {...}
  }
}
```

## 🎯 Supported Document Types

### Auto-Detected Types
- **Bank Statements**: Account numbers, balances, transactions
- **IBAN Documents**: IBAN, SWIFT codes, bank details
- **Invoices**: Invoice number, amounts, dates, vendor info
- **Receipts**: Receipt number, payment method, totals

### Common Fields
- Financial: `invoice_number`, `total_amount`, `tax_amount`, `iban`, `swift_code`
- Banking: `account_number`, `opening_balance`, `closing_balance`, `transactions`
- Personal: `email`, `phone`, `address`, `customer_name`
- Dates: `date`, `due_date`, `statement_period`

## ⚙️ Configuration

Environment variables (`.env` file):

```bash
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4-vision-preview
MAX_FILE_SIZE_MB=10
LOG_LEVEL=INFO
HOST=0.0.0.0
PORT=8000
```

## 🏗️ Architecture

```
document_extractor/
├── api/                    # FastAPI application
│   ├── main.py            # API endpoints (3 main routes)
│   └── models.py          # Pydantic models
├── core/                  # Core business logic
│   └── processor.py       # Document orchestrator
├── adapters/              # Processing strategies
│   ├── text_adapter.py    # Fast text extraction
│   ├── vision_adapter.py  # GPT-4 Vision processing
│   └── multilingual_adapter.py  # Multi-language support
├── config/                # Configuration
│   └── settings.py        # Environment settings
└── examples/              # Usage examples
```

## 🔧 Processing Modes

- **`auto`** (default): Text first, Vision fallback - optimal speed/cost
- **`text`**: Text-only extraction - fast, low cost
- **`vision`**: AI Vision only - best for complex layouts

## 📈 Performance

- **Text extraction**: 100-500ms (most documents)
- **Vision API**: 2-5s (complex layouts)
- **Auto mode**: Intelligently optimizes speed vs accuracy
- **Throughput**: ~100-500 docs/hour (depending on complexity)

## 🔒 Limitations

- Max file size: 10MB (configurable)
- Vision API requires internet + OpenAI key
- Complex tables may require vision processing
- Excel formulas are evaluated, not preserved

## 🐛 Troubleshooting

### Field not found
- Try `processing_level=vision` for complex layouts
- Verify field name matches document content
- Check document quality and readability

### Low confidence scores
- Review extracted values manually
- Consider using vision mode
- Check for poor scan quality

### API errors
- Verify `OPENAI_API_KEY` is set correctly
- Check API key has GPT-4 Vision access
- Ensure file size is within limits

## 📝 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/extract` | POST | Extract specified fields |
| `/extract/auto` | POST | Auto-detect and extract |
| `/analyze/image` | POST | Image intent analysis |
| `/supported-types` | GET | List supported formats |
| `/docs` | GET | Interactive API documentation |

## 🧪 Testing

```bash
# Run test script
python examples/test_extraction.py

# Or use pytest
pytest tests/
```

## 🚢 Docker Deployment

```bash
# Build and run
docker-compose up -d

# Check logs
docker-compose logs -f

# Stop
docker-compose down
```

## 📚 Advanced Examples

### Bank Statement Extraction
```python
response = requests.post(
    'http://localhost:8000/extract/auto',
    files={'file': open('statement.pdf', 'rb')}
)
transactions = response.json()['fields']['transactions']['value']
```

### Multi-language IBAN Document
```python
# Automatically handles Arabic, English, French
response = requests.post(
    'http://localhost:8000/extract',
    files={'file': open('arabic_iban.pdf', 'rb')},
    data={'fields': 'iban,swift_code,bank_name,account_holder'}
)
```

### Custom Fields
```python
response = requests.post(
    'http://localhost:8000/extract',
    files={'file': open('custom.pdf', 'rb')},
    data={
        'fields': 'custom_field1,custom_field2',
        'document_hint': 'contract'
    }
)
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing`)
5. Open a Pull Request

## 📄 License

MIT License - See LICENSE file for details

## 🆘 Support

- 📖 Documentation: `/docs` endpoint when running
- 🐛 Issues: Create a GitHub issue
- 💬 Questions: Check existing issues first

---

**Built with FastAPI, pdfplumber, OpenAI GPT-4 Vision**
