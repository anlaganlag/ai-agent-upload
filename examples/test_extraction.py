#!/usr/bin/env python
"""
Example script to test document extraction
"""
import asyncio
import httpx
import os
from pathlib import Path


API_URL = "http://localhost:8000"


async def test_health_check():
    """Test health check endpoint"""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_URL}/")
        print("Health Check:")
        print(response.json())
        print()


async def test_pdf_extraction():
    """Test PDF document extraction"""
    # Find a test PDF file
    test_files_dir = Path(__file__).parent.parent.parent  # Go up to project root
    pdf_files = list(test_files_dir.glob("*.pdf"))

    if not pdf_files:
        print("No PDF files found for testing")
        return

    pdf_file = pdf_files[0]
    print(f"Testing with PDF: {pdf_file.name}")

    async with httpx.AsyncClient(timeout=30.0) as client:
        with open(pdf_file, 'rb') as f:
            files = {'file': (pdf_file.name, f, 'application/pdf')}
            data = {
                'fields': 'invoice_number,total_amount,date,customer_name',
                'processing_level': 'auto',
                'document_hint': 'invoice'
            }

            response = await client.post(
                f"{API_URL}/extract",
                files=files,
                data=data
            )

        if response.status_code == 200:
            result = response.json()
            print(f"Success: {result['success']}")
            print(f"Extraction Rate: {result['summary']['extraction_rate']}")
            print("\nExtracted Fields:")
            for field, data in result['fields'].items():
                print(f"  {field}: {data['value']} (confidence: {data['confidence']})")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
    print()


async def test_excel_extraction():
    """Test Excel document extraction"""
    # Create a simple test Excel file
    import pandas as pd

    test_file = "test_data.xlsx"

    # Create sample data
    df = pd.DataFrame({
        'Invoice Number': ['INV-2024-001', 'INV-2024-002'],
        'Date': ['2024-01-15', '2024-01-16'],
        'Customer': ['John Doe', 'Jane Smith'],
        'Total Amount': [1234.56, 2345.67]
    })

    df.to_excel(test_file, index=False)

    print(f"Testing with Excel: {test_file}")

    async with httpx.AsyncClient(timeout=30.0) as client:
        with open(test_file, 'rb') as f:
            files = {'file': (test_file, f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
            data = {
                'fields': 'invoice_number,total_amount,date,customer',
                'processing_level': 'text'
            }

            response = await client.post(
                f"{API_URL}/extract",
                files=files,
                data=data
            )

        if response.status_code == 200:
            result = response.json()
            print(f"Success: {result['success']}")
            print("\nExtracted Fields:")
            for field, data in result['fields'].items():
                print(f"  {field}: {data['value']} (method: {data['method']})")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)

    # Clean up
    os.remove(test_file)
    print()


async def test_image_extraction():
    """Test image extraction with Vision API"""
    # Find test image files
    test_files_dir = Path(__file__).parent.parent.parent
    image_files = list(test_files_dir.glob("*.png")) + list(test_files_dir.glob("*.jpg"))

    if not image_files:
        print("No image files found for testing")
        return

    image_file = image_files[0]
    print(f"Testing with Image: {image_file.name}")

    async with httpx.AsyncClient(timeout=30.0) as client:
        with open(image_file, 'rb') as f:
            files = {'file': (image_file.name, f, 'image/png')}
            data = {
                'fields': 'text,numbers,date',
                'processing_level': 'vision',
                'document_hint': 'document'
            }

            response = await client.post(
                f"{API_URL}/extract",
                files=files,
                data=data
            )

        if response.status_code == 200:
            result = response.json()
            print(f"Success: {result['success']}")
            print(f"Processing Time: {result['metadata']['processing_time_ms']}ms")
            print("\nExtracted Fields:")
            for field, data in result['fields'].items():
                print(f"  {field}: {data['value']}")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
    print()


async def test_json_endpoint():
    """Test JSON request endpoint"""
    # Create a simple CSV for testing
    test_file = "test_data.csv"

    with open(test_file, 'w') as f:
        f.write("Invoice Number,Date,Amount\n")
        f.write("INV-001,2024-01-15,1000.00\n")
        f.write("INV-002,2024-01-16,2000.00\n")

    print(f"Testing JSON endpoint with CSV: {test_file}")

    async with httpx.AsyncClient(timeout=30.0) as client:
        with open(test_file, 'rb') as f:
            files = {'file': (test_file, f, 'text/csv')}

            # JSON request body
            json_data = {
                'fields': ['invoice_number', 'date', 'amount'],
                'processing_level': 'text',
                'options': {
                    'document_hint': 'invoice_list'
                }
            }

            response = await client.post(
                f"{API_URL}/extract/json",
                files=files,
                json=json_data
            )

        if response.status_code == 200:
            result = response.json()
            print(f"Extraction successful!")
            print(f"Methods used: {result['metadata']['methods_used']}")
        else:
            print(f"Error: {response.status_code}")

    # Clean up
    os.remove(test_file)
    print()


async def main():
    """Run all tests"""
    print("=" * 50)
    print("Document Extractor API Tests")
    print("=" * 50)
    print()

    # Test health check
    await test_health_check()

    # Test different file types
    await test_pdf_extraction()
    await test_excel_extraction()
    await test_image_extraction()
    await test_json_endpoint()

    print("Tests completed!")


if __name__ == "__main__":
    print("\nMake sure the API server is running:")
    print("  cd document_extractor")
    print("  python -m uvicorn api.main:app --reload")
    print()
    input("Press Enter to continue with tests...")

    asyncio.run(main())