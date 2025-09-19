#!/usr/bin/env python
"""
Direct test of Arabic PDF extraction
"""
import asyncio
from adapters.multilingual_adapter import MultilingualAdapter
import pdfplumber

async def test():
    # Extract text from PDF
    with pdfplumber.open("Bank_IBAN_Letter_Arabic.pdf") as pdf:
        text = pdf.pages[0].extract_text()
        print("Extracted text from PDF:")
        print(text)
        print("\n" + "="*60 + "\n")

    # Test multilingual adapter
    adapter = MultilingualAdapter()
    text_bytes = text.encode('utf-8')

    fields = ['bank_name', 'account_holder', 'iban', 'swift_code']
    results = await adapter.extract(text_bytes, fields, {})

    print("Extraction Results:")
    for field, result in results.items():
        if result.extracted:
            print(f"✅ {field}: {result.value}")
        else:
            print(f"❌ {field}: Not found")

asyncio.run(test())