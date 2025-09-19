#!/usr/bin/env python
"""
Debug test for PDF extraction
"""
import asyncio
import httpx
from pathlib import Path

API_URL = "http://localhost:8000"

async def test_pdf():
    pdf_file = "Bank_IBAN_Letter_English.pdf"

    if not Path(pdf_file).exists():
        print(f"File not found: {pdf_file}")
        return

    print(f"Testing with: {pdf_file}")

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Test auto extraction
        print("\n1. Testing /extract/auto endpoint:")
        with open(pdf_file, 'rb') as f:
            files = {'file': (pdf_file, f, 'application/pdf')}

            response = await client.post(
                f"{API_URL}/extract/auto",
                files=files
            )

            print(f"Status Code: {response.status_code}")
            data = response.json()
            print(f"Success: {data.get('success')}")

            if data.get('fields'):
                print("\nExtracted fields:")
                for field, info in data['fields'].items():
                    print(f"  {field}: {info.get('value')} (extracted: {info.get('extracted')})")

            if data.get('errors'):
                print(f"\nErrors: {data['errors']}")

            print(f"\nFull response:")
            import json
            print(json.dumps(data, indent=2))

if __name__ == "__main__":
    asyncio.run(test_pdf())