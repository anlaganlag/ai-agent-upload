"""
Debug version to trace opening balance extraction
"""
import asyncio
import re
import pdfplumber
from io import BytesIO
from adapters.multilingual_adapter import MultilingualAdapter

async def debug_extraction():
    with open('statement.pdf', 'rb') as f:
        pdf_content = f.read()

    # First, manually check if pattern matches
    text = ""
    with pdfplumber.open(BytesIO(pdf_content)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"

    print("Manual pattern test:")
    pattern = r'OPENING\s+BALANCE\s+([\d,]+\.?\d*)'
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        print(f"✓ Manual match found: {match.group(1)}")
    else:
        print("✗ No manual match")

    # Now test with adapter
    print("\nAdapter extraction:")
    adapter = MultilingualAdapter()

    # Test just opening_balance
    results = await adapter.extract(
        pdf_content,
        ['opening_balance'],
        {'file_type': 'pdf'}
    )

    result = results.get('opening_balance')
    if result:
        print(f"Extracted: {result.extracted}")
        print(f"Value: {result.value}")
        print(f"Error: {result.error}")
        print(f"Method: {result.method}")

if __name__ == "__main__":
    asyncio.run(debug_extraction())
