#!/usr/bin/env python
"""
Test script for automatic document type detection and extraction
测试自动文档类型识别和提取功能
"""
import asyncio
import httpx
from pathlib import Path
import json


API_URL = "http://localhost:8000"


async def test_auto_extraction(file_path: str, description: str):
    """Test automatic extraction for a specific file"""
    print(f"\n{'='*60}")
    print(f"Testing: {description}")
    print(f"File: {file_path}")
    print('='*60)

    if not Path(file_path).exists():
        print(f"⚠️  File not found: {file_path}")
        print("Please provide a test file at this location.")
        return

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Test 1: Auto extraction endpoint
        print("\n1. Testing /extract/auto endpoint:")
        with open(file_path, 'rb') as f:
            files = {'file': (Path(file_path).name, f, 'application/octet-stream')}

            try:
                response = await client.post(
                    f"{API_URL}/extract/auto",
                    files=files
                )

                if response.status_code == 200:
                    result = response.json()
                    print(f"✅ Success!")

                    # Show detected document type if available
                    if 'metadata' in result and 'document_type' in result['metadata']:
                        print(f"📄 Detected Document Type: {result['metadata']['document_type']}")

                    print(f"📊 Extraction Rate: {result['summary']['extraction_rate']}")
                    print("\n📋 Extracted Fields:")
                    for field, data in result['fields'].items():
                        if data['value'] is not None:
                            value_str = str(data['value'])
                            if len(value_str) > 100:
                                value_str = value_str[:100] + "..."
                            print(f"  • {field}: {value_str}")
                            if data.get('confidence'):
                                print(f"    Confidence: {data['confidence']}")
                else:
                    print(f"❌ Error: {response.status_code}")
                    print(response.text)
            except Exception as e:
                print(f"❌ Exception: {str(e)}")

        # Test 2: Regular endpoint with auto field
        print("\n2. Testing /extract endpoint with 'auto' field:")
        with open(file_path, 'rb') as f:
            files = {'file': (Path(file_path).name, f, 'application/octet-stream')}
            data = {
                'fields': 'auto',
                'processing_level': 'vision'
            }

            try:
                response = await client.post(
                    f"{API_URL}/extract",
                    files=files,
                    data=data
                )

                if response.status_code == 200:
                    print("✅ Success with auto field!")
                else:
                    print(f"❌ Error: {response.status_code}")
            except Exception as e:
                print(f"❌ Exception: {str(e)}")


async def create_test_files():
    """Create sample test files for testing"""
    print("\n📝 Creating sample test files...")

    # Create a simple text file with IBAN information
    iban_content = """
    Bank Account Information

    Account Holder: John Smith
    Bank Name: Deutsche Bank AG
    IBAN: DE89 3704 0044 0532 0130 00
    SWIFT/BIC: DEUTDEFF
    Bank Address: Frankfurt, Germany
    """

    with open("test_iban.txt", "w") as f:
        f.write(iban_content)
    print("✅ Created test_iban.txt")

    # Create a simple invoice text
    invoice_content = """
    INVOICE

    Invoice Number: INV-2024-001234
    Date: 2024-01-15

    Bill To:
    Customer Name: ABC Corporation

    From:
    Vendor Name: XYZ Services Ltd.

    Items:
    - Consulting Services: $5,000.00
    - Software License: $2,500.00

    Subtotal: $7,500.00
    Tax (10%): $750.00
    Total Amount: $8,250.00
    """

    with open("test_invoice.txt", "w") as f:
        f.write(invoice_content)
    print("✅ Created test_invoice.txt")

    return ["test_iban.txt", "test_invoice.txt"]


async def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("🚀 Document Auto-Extraction Test Suite")
    print("="*60)

    # Check if server is running
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_URL}/")
            if response.status_code == 200:
                print("✅ Server is running")
            else:
                print("❌ Server returned unexpected status")
    except:
        print("❌ Cannot connect to server at", API_URL)
        print("Please start the server with:")
        print("  python -m uvicorn api.main:app --reload")
        return

    # Create test files
    test_files = await create_test_files()

    # Test scenarios
    test_cases = [
        ("test_iban.txt", "IBAN Document (Text File)"),
        ("test_invoice.txt", "Invoice Document (Text File)"),
    ]

    # Add real files if they exist
    real_files = [
        ("sample_iban.pdf", "IBAN Document (PDF)"),
        ("sample_invoice.pdf", "Invoice (PDF)"),
        ("sample_statement.pdf", "Bank Statement (PDF)"),
        ("sample_receipt.jpg", "Receipt (Image)"),
    ]

    for file_path, description in real_files:
        if Path(file_path).exists():
            test_cases.append((file_path, description))

    # Run tests
    for file_path, description in test_cases:
        await test_auto_extraction(file_path, description)

    print("\n" + "="*60)
    print("✅ Test Suite Completed!")
    print("="*60)

    # Cleanup
    print("\n🧹 Cleaning up test files...")
    for file in test_files:
        if Path(file).exists():
            Path(file).unlink()
            print(f"✅ Deleted {file}")


if __name__ == "__main__":
    print("\n📋 Instructions:")
    print("1. Make sure the API server is running:")
    print("   cd document_extractor")
    print("   python -m uvicorn api.main:app --reload")
    print("\n2. Optionally, place test files in the current directory:")
    print("   - sample_iban.pdf (IBAN document)")
    print("   - sample_invoice.pdf (Invoice)")
    print("   - sample_statement.pdf (Bank statement)")
    print("   - sample_receipt.jpg (Receipt image)")
    print("\nPress Enter to continue...")
    input()

    asyncio.run(main())