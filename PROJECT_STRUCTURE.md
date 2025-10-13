# Project Structure

Clean, maintainable architecture for document extraction service.

## 📁 Directory Layout

```
document_extractor/
├── api/                        # API Layer
│   ├── __init__.py
│   ├── main.py                # FastAPI app & endpoints (simplified)
│   └── models.py              # Pydantic request/response models
│
├── core/                       # Business Logic
│   ├── __init__.py
│   └── processor.py           # Document processing orchestrator
│
├── adapters/                   # Processing Strategies
│   ├── __init__.py
│   ├── base.py                # Base adapter interface
│   ├── text_adapter.py        # Fast text extraction (PDF/Excel/CSV)
│   ├── vision_adapter.py      # GPT-4 Vision processing
│   ├── multilingual_adapter.py # Multi-language support
│   └── image_intent_adapter.py # Image analysis
│
├── config/                     # Configuration
│   ├── __init__.py
│   └── settings.py            # Environment settings
│
├── examples/                   # Usage Examples
│   └── test_extraction.py     # Sample test script
│
├── utils/                      # Utilities (optional)
│   ├── __init__.py
│   └── pdf_converter.py       # PDF utilities
│
├── .env.example               # Environment template
├── .gitignore                 # Git ignore rules
├── requirements.txt           # Python dependencies (cleaned)
├── Dockerfile                 # Docker configuration
├── docker-compose.yml         # Docker Compose setup
├── README.md                  # Main documentation
├── QUICKSTART.md              # Quick start guide
├── CLAUDE.md                  # Claude AI instructions
└── PROJECT_STRUCTURE.md       # This file
```

## 🏗️ Architecture Layers

### 1. API Layer (`api/`)
**Purpose:** HTTP endpoints and request handling

- **main.py** (177 lines, simplified from 481)
  - 3 main endpoints: `/extract`, `/extract/auto`, `/analyze/image`
  - File validation and error handling
  - Response formatting

- **models.py**
  - Pydantic models for type safety
  - Request/response schemas

### 2. Core Layer (`core/`)
**Purpose:** Business logic orchestration

- **processor.py** (394 lines)
  - `DocumentProcessor` class - main orchestrator
  - File type detection
  - Adapter selection logic
  - Document type auto-detection
  - Result aggregation

### 3. Adapter Layer (`adapters/`)
**Purpose:** Different extraction strategies

- **base.py**
  - `BaseAdapter` abstract class
  - `ExtractionResult` data structure
  - Common utilities

- **text_adapter.py** (348 lines)
  - Fast text extraction using pdfplumber/pandas
  - Regex pattern matching
  - Field-specific parsing (IBAN, dates, amounts, etc.)

- **vision_adapter.py** (385 lines)
  - GPT-4 Vision API integration
  - Document type templates
  - Intelligent prompting

- **multilingual_adapter.py**
  - Multi-language field mapping
  - Arabic/English/Chinese/French support
  - Bank statement table extraction
  - IBAN/SWIFT specialized extraction

- **image_intent_adapter.py**
  - Image content analysis
  - Product recommendation logic

### 4. Config Layer (`config/`)
**Purpose:** Application configuration

- **settings.py**
  - Environment variable management
  - Default values
  - Type validation

## 🔄 Data Flow

```
User Request (PDF/Excel/CSV/Image)
    ↓
api/main.py (Endpoint)
    ↓
core/processor.py (Orchestrator)
    ↓ (selects adapter)
    ├─→ adapters/text_adapter.py (for PDFs/Excel/CSV)
    ├─→ adapters/vision_adapter.py (for images or fallback)
    └─→ adapters/multilingual_adapter.py (for bank statements/multi-lang)
    ↓
ProcessingResult (unified format)
    ↓
ExtractionResponse (JSON)
    ↓
User Response
```

## 🎯 Key Design Patterns

### 1. Adapter Pattern
Different extraction strategies with unified interface:
- `TextAdapter` - Fast text parsing
- `VisionAdapter` - AI-powered extraction
- `MultilingualAdapter` - Language-aware processing

### 2. Strategy Pattern
Runtime selection of processing method:
```python
if file_type == 'pdf' and 'transactions' in fields:
    use MultilingualAdapter
elif file_type == 'image':
    use VisionAdapter
else:
    use TextAdapter with fallback to Vision
```

### 3. Template Method
Document type templates in VisionAdapter:
- IBAN document template
- Invoice template
- Bank statement template
- Receipt template

### 4. Factory Pattern
`DocumentProcessor` creates appropriate adapters dynamically

## 📊 Code Metrics

| Component | Lines | Purpose | Complexity |
|-----------|-------|---------|------------|
| api/main.py | 177 | API endpoints | Low |
| core/processor.py | 394 | Orchestration | Medium |
| adapters/text_adapter.py | 348 | Text extraction | Medium |
| adapters/vision_adapter.py | 385 | AI extraction | Medium |
| adapters/multilingual_adapter.py | ~800 | Multi-language | High |

**Total Core Code:** ~2,100 lines (clean, maintainable)

## 🧹 Cleanup Summary

### Removed Files (37 files)
- Debug scripts: `debug_*.py`, `analyze_*.py`, `test_*.py`
- Analysis files: `find_*.py`, `extract_all_*.py`
- Temporary docs: `HSBC_*.md`, `LATYMER_*.md`, `FIXES_*.md`
- Output files: `*.txt`, `*.json` (except configs)

### Simplified Code
- **main.py**: 481 → 177 lines (63% reduction)
  - Removed redundant `/extract/json` endpoint
  - Simplified `/extract/auto` endpoint
  - Consolidated duplicate logic

### Optimized Dependencies
- Removed: `pdf2image`, `PyMuPDF`, `python-magic`, `aiofiles`
- Kept only essential: FastAPI, pdfplumber, pandas, OpenAI
- Result: Faster installation, smaller Docker image

## 🚀 Extension Points

### Adding New Document Types
1. Update `processor._detect_fields_from_text()` with detection rules
2. Add field patterns to `text_adapter.py`
3. Optionally add template to `vision_adapter.py`

### Adding New Languages
1. Extend field mappings in `multilingual_adapter.py`
2. Add patterns for new language
3. Test with sample documents

### Adding New Endpoints
1. Add route in `api/main.py`
2. Add models in `api/models.py`
3. Implement logic in `core/processor.py`

## 📝 Best Practices

### Code Organization
- Keep adapters independent and testable
- Single responsibility per module
- Clear separation of concerns

### Error Handling
- Graceful degradation (text → vision fallback)
- Detailed error messages
- Proper HTTP status codes

### Performance
- Text extraction first (fast)
- Vision only when needed (cost-effective)
- Async operations where possible

### Maintainability
- Type hints throughout
- Comprehensive docstrings
- Self-documenting code

## 🔧 Development Workflow

```bash
# 1. Setup
pip install -r requirements.txt

# 2. Configure
cp .env.example .env

# 3. Develop
python -m api.main  # Run server
# Edit code
# Test at http://localhost:8000/docs

# 4. Test
pytest tests/

# 5. Deploy
docker-compose up --build
```

## 📈 Scalability Considerations

### Current Design
- Single instance handling ~100-500 docs/hour
- Stateless API (easy to scale horizontally)
- No database dependencies

### To Scale Up
1. Add Redis caching for repeated documents
2. Use message queue (RabbitMQ/Redis) for async processing
3. Deploy multiple instances behind load balancer
4. Add monitoring (Prometheus, Grafana)

## 🔒 Security Notes

- File size validation (prevent DoS)
- No file storage (stateless processing)
- Environment-based secrets
- CORS configuration available
- Input sanitization in adapters

---

**Clean. Simple. Maintainable.** ✨
