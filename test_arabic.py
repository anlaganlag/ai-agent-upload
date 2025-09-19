#!/usr/bin/env python
"""
Test Arabic IBAN document extraction
"""
import asyncio
import httpx
from pathlib import Path

API_URL = "http://localhost:8000"


async def test_arabic_pdf():
    """Test Arabic PDF extraction"""

    # List of potential Arabic PDF files to test
    arabic_files = [
        "arabic_iban.pdf",
        "Bank_IBAN_Letter_Arabic.pdf",
        # Add your Arabic PDF filename here
    ]

    # Find the first existing file
    test_file = None
    for filename in arabic_files:
        if Path(filename).exists():
            test_file = filename
            break

    if not test_file:
        print("⚠️  No Arabic PDF file found. Please place an Arabic PDF in the current directory.")
        print("Expected filenames:", arabic_files)
        return

    print(f"\n{'='*60}")
    print(f"Testing Arabic Document: {test_file}")
    print('='*60)

    async with httpx.AsyncClient(timeout=60.0) as client:
        # Test auto extraction endpoint
        print("\n📝 Testing automatic extraction for Arabic document...")

        with open(test_file, 'rb') as f:
            files = {'file': (test_file, f, 'application/pdf')}

            try:
                response = await client.post(
                    f"{API_URL}/extract/auto",
                    files=files
                )

                if response.status_code == 200:
                    result = response.json()
                    print(f"\n✅ Success! Document processed")

                    # Check if Vision API was used
                    methods = result.get('metadata', {}).get('methods_used', [])
                    if 'vision_api' in methods:
                        print("✅ Vision API was used (as expected for Arabic)")
                    else:
                        print("⚠️  Text extraction was used:", methods)

                    print(f"\n📊 Extraction Results:")
                    print(f"Success: {result['success']}")
                    print(f"Extraction Rate: {result['summary']['extraction_rate']}")

                    print("\n📋 Extracted Fields:")
                    for field, data in result['fields'].items():
                        if data['value'] is not None:
                            print(f"  • {field}: {data['value']}")
                            if data.get('confidence'):
                                print(f"    Confidence: {data['confidence']}")

                    # Display any errors
                    if result.get('errors'):
                        print("\n⚠️  Errors encountered:")
                        for error in result['errors']:
                            print(f"  - {error}")

                else:
                    print(f"❌ Error: {response.status_code}")
                    print(response.text)

            except Exception as e:
                print(f"❌ Exception occurred: {str(e)}")


async def test_arabic_text():
    """Create and test a simple Arabic text file"""
    print("\n📝 Creating Arabic test file...")

    # Create Arabic IBAN content
    arabic_content = """
تاريخ: ١١ أغسطس ٢٠٢٥

إلى من يهمه الأمر،

هذه الرسالة لتأكيد أن رقم الآيبان التالي يخص صاحب الحساب المذكور أدناه:

اسم البنك: بنك الخليج الدولي
صاحب الحساب: السيد جون دو
رقم الآيبان: SA03 8000 0000 6080 1016 7519
رمز السويفت: GULFSARIXXX

هذا الحساب نشط وبحالة جيدة مع بنكنا.

مع التحية،
بنك الخليج الدولي
"""

    # Save as text file
    with open("test_arabic.txt", "w", encoding="utf-8") as f:
        f.write(arabic_content)

    print("✅ Created test_arabic.txt")

    # Test extraction
    async with httpx.AsyncClient(timeout=30.0) as client:
        with open("test_arabic.txt", 'rb') as f:
            files = {'file': ("test_arabic.txt", f, 'text/plain')}

            response = await client.post(
                f"{API_URL}/extract/auto",
                files=files
            )

            if response.status_code == 200:
                result = response.json()
                print("\n✅ Arabic text file processed successfully!")

                print("\n📋 Extracted from Arabic text:")
                for field, data in result['fields'].items():
                    if data.get('value'):
                        print(f"  • {field}: {data['value']}")
            else:
                print(f"❌ Error processing Arabic text: {response.status_code}")

    # Cleanup
    Path("test_arabic.txt").unlink()
    print("\n🧹 Cleaned up test file")


async def main():
    """Run all Arabic document tests"""
    print("\n" + "="*60)
    print("🌍 Arabic Document Extraction Test Suite")
    print("="*60)

    # Check server
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_URL}/")
            if response.status_code == 200:
                print("✅ Server is running")
            else:
                print("❌ Server error")
                return
    except:
        print(f"❌ Cannot connect to server at {API_URL}")
        print("Please start the server with:")
        print("  python -m uvicorn api.main:app --reload")
        return

    # Run tests
    await test_arabic_pdf()
    await test_arabic_text()

    print("\n" + "="*60)
    print("✅ Arabic Test Suite Completed!")
    print("="*60)


if __name__ == "__main__":
    print("\n📋 Arabic Document Support Test")
    print("\nThis will test extraction from Arabic IBAN documents.")
    print("\nPress Enter to continue...")
    input()

    asyncio.run(main())