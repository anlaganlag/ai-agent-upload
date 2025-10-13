# 🚀 Quick Start Guide

Get started in 5 minutes!

## 1️⃣ Install

```bash
cd document_extractor
pip install -r requirements.txt
```

## 2️⃣ Configure

Create `.env` file:

```bash
OPENAI_API_KEY=your_openai_api_key_here
```

## 3️⃣ Run

```bash
python -m api.main
```

Server starts at `http://localhost:8000` 🎉

## 4️⃣ Test

### Web Browser
Open `http://localhost:8000/docs` for interactive testing

### Command Line

```bash
# Auto-extract (recommended - detects document type)
curl -X POST "http://localhost:8000/extract/auto" \
  -F "file=@your_document.pdf"

# Extract specific fields
curl -X POST "http://localhost:8000/extract" \
  -F "file=@invoice.pdf" \
  -F "fields=invoice_number,total_amount,date"
```

### Python

```python
import requests

response = requests.post(
    'http://localhost:8000/extract/auto',
    files={'file': open('document.pdf', 'rb')}
)

print(response.json())
```

## 📋 Common Examples

### Bank Statement
```bash
curl -X POST "http://localhost:8000/extract/auto" \
  -F "file=@bank_statement.pdf"
```
**Returns:** account_number, opening_balance, closing_balance, transactions

### IBAN Document
```bash
curl -X POST "http://localhost:8000/extract" \
  -F "file=@iban_doc.pdf" \
  -F "fields=iban,swift_code,bank_name,account_holder"
```

### Invoice
```bash
curl -X POST "http://localhost:8000/extract" \
  -F "file=@invoice.pdf" \
  -F "fields=invoice_number,total_amount,date,vendor_name"
```

## 🎯 Processing Modes

- **`auto`** (recommended): Fast text extraction + AI fallback
- **`text`**: Text-only (fastest, cheapest)
- **`vision`**: AI-only (best for complex layouts)

## 💡 Tips

1. Always try `/extract/auto` first - it's smart!
2. Use `text` mode for simple PDFs to save costs
3. Use `vision` mode for scanned documents or images
4. Multi-language support built-in (Arabic, English, Chinese, French)

## ❓ Troubleshooting

| Issue | Solution |
|-------|----------|
| "OPENAI_API_KEY not set" | Create `.env` file with your key |
| "Field not found" | Try `/extract/auto` or `vision` mode |
| "Module not found" | Run `pip install -r requirements.txt` |
| Low confidence | Check document quality, try `vision` mode |

## 📚 Next Steps

- Read full [README.md](README.md)
- Explore `/docs` endpoint
- Check `examples/` folder
- Join our community

---

**Need help?** Open an issue or check the documentation!
