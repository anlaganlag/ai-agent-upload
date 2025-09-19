#!/usr/bin/env python
"""
Test multilingual lightweight extraction
"""
import asyncio
from adapters.multilingual_adapter import MultilingualAdapter

async def test_arabic_text():
    """Test Arabic text extraction"""

    # Arabic IBAN document text
    arabic_text = """
    التاريخ: ١١ أغسطس ٢٠٢٥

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

    print("Testing Arabic Text Extraction")
    print("=" * 60)

    adapter = MultilingualAdapter()

    # Convert text to bytes
    text_bytes = arabic_text.encode('utf-8')

    # Extract fields
    fields = ['bank_name', 'account_holder', 'iban', 'swift_code', 'date']
    results = await adapter.extract(text_bytes, fields)

    print("\nExtracted Fields:")
    for field, result in results.items():
        if result.extracted:
            print(f"✅ {field}: {result.value}")
        else:
            print(f"❌ {field}: Not found")

    print("\n" + "=" * 60)


async def test_english_text():
    """Test English text extraction"""

    english_text = """
    Date: 11 August 2025

    To Whom It May Concern,

    This letter confirms the following IBAN belongs to the account holder listed below:

    Bank Name: Gulf International Bank
    Account Holder: Mr. John Doe
    IBAN: SA03 8000 0000 6080 1016 7519
    SWIFT Code: GULFSARIXXX

    This account is active and in good standing with our bank.

    Sincerely,
    Gulf International Bank
    """

    print("\nTesting English Text Extraction")
    print("=" * 60)

    adapter = MultilingualAdapter()
    text_bytes = english_text.encode('utf-8')

    fields = ['bank_name', 'account_holder', 'iban', 'swift_code', 'date']
    results = await adapter.extract(text_bytes, fields)

    print("\nExtracted Fields:")
    for field, result in results.items():
        if result.extracted:
            print(f"✅ {field}: {result.value}")
        else:
            print(f"❌ {field}: Not found")

    print("\n" + "=" * 60)


async def test_mixed_text():
    """Test mixed language text"""

    mixed_text = """
    التاريخ/Date: 11 August 2025

    Bank Name/اسم البنك: Gulf International Bank / بنك الخليج الدولي
    Account Holder/صاحب الحساب: Mr. John Doe
    IBAN/رقم الآيبان: SA03 8000 0000 6080 1016 7519
    SWIFT Code/رمز السويفت: GULFSARIXXX
    """

    print("\nTesting Mixed Language Extraction")
    print("=" * 60)

    adapter = MultilingualAdapter()
    text_bytes = mixed_text.encode('utf-8')

    fields = ['bank_name', 'account_holder', 'iban', 'swift_code', 'date']
    results = await adapter.extract(text_bytes, fields)

    print("\nExtracted Fields:")
    for field, result in results.items():
        if result.extracted:
            print(f"✅ {field}: {result.value}")
        else:
            print(f"❌ {field}: Not found")

    print("\n" + "=" * 60)


async def main():
    """Run all tests"""
    print("\n🌍 Multilingual Lightweight Extraction Test")
    print("=" * 60)

    await test_english_text()
    await test_arabic_text()
    await test_mixed_text()

    print("\n✅ All tests completed!")


if __name__ == "__main__":
    asyncio.run(main())