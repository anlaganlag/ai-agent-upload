# 🚀 Quick Start Guide

## 1️⃣ Setup (One-time)

```bash
# Navigate to project directory
cd document_extractor

# Copy environment template
cp .env.example .env

# Edit .env and add your OpenAI API key
# OPENAI_API_KEY=sk-your-key-here

# Install dependencies
pip install -r requirements.txt
```

## 2️⃣ Start the Service

```bash
# Option A: Using the run script
./run.sh

# Option B: Using Python directly
python -m uvicorn api.main:app --reload

# Option C: Using Docker
docker-compose up
```

## 3️⃣ Test the API

### Using cURL

```bash
# Extract from a PDF
curl -X POST "http://localhost:8000/extract" \
  -F "file=@test.pdf" \
  -F "fields=invoice_number,total_amount,date" \
  -F "processing_level=auto"
```

### Using Python

```python
import requests

# Upload file and extract fields
response = requests.post(
    "http://localhost:8000/extract",
    files={'file': open('invoice.pdf', 'rb')},
    data={
        'fields': 'invoice_number,total_amount,date',
        'processing_level': 'auto'
    }
)

result = response.json()
print(result)
```

## 4️⃣ View API Documentation

Open your browser and go to:
- Interactive docs: http://localhost:8000/docs
- Alternative docs: http://localhost:8000/redoc

## 📝 Common Field Names

- **Invoice/Receipt**: invoice_number, total_amount, date, vendor_name, customer_name
- **Bank Statement**: account_number, balance, transaction_date, transaction_amount
- **General**: email, phone, address, name, description

## ⚡ Processing Levels

- **auto** (default): Smart mode - tries text first, uses AI if needed
- **text**: Fast mode - text extraction only
- **vision**: AI mode - uses GPT-4 Vision (slower but handles any layout)

## 🎯 Tips

1. Start with `auto` mode - it's optimized for speed and accuracy
2. Use `text` mode for simple PDFs to save API costs
3. Use `vision` mode for scanned documents or complex layouts
4. Provide `document_hint` for better extraction accuracy

## ❓ Troubleshooting

- **"Field not found"**: Try using `vision` mode or check field names
- **Timeout errors**: Reduce file size or use `text` mode
- **API key errors**: Verify your OpenAI API key in `.env`

## 📦 Test Files

Place test files in the current directory:
- Any PDF files for invoice/document testing
- Excel files (.xlsx) for spreadsheet testing
- Image files (.jpg, .png) for vision testing
- CSV files for simple data extraction