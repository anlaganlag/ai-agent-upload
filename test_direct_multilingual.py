"""
Direct test of multilingual adapter with debugging
"""
import asyncio
from adapters.multilingual_adapter import MultilingualAdapter
import logging

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

async def test():
    adapter = MultilingualAdapter()

    # Read PDF
    with open('statement.pdf', 'rb') as f:
        pdf_content = f.read()

    print("Testing individual field extraction...")
    print("=" * 60)

    # Test each field individually
    fields_to_test = [
        'card_account_number',
        'statement_period',
        'opening_balance',
        'closing_balance',
    ]

    for field in fields_to_test:
        print(f"\nTesting {field}:")
        print("-" * 40)

        results = await adapter.extract(
            pdf_content,
            [field],
            {'file_type': 'pdf'}
        )

        result = results.get(field)
        if result and result.extracted:
            print(f"✓ Extracted: {result.value}")
            print(f"  Method: {result.method}")
            print(f"  Confidence: {result.confidence}")
        else:
            print(f"✗ Not extracted")
            if result:
                print(f"  Error: {result.error}")

    # Now test all together with transactions
    print("\n" + "=" * 60)
    print("Testing all fields together:")
    print("-" * 40)

    all_results = await adapter.extract(
        pdf_content,
        ['card_account_number', 'statement_period', 'opening_balance', 'closing_balance', 'transactions'],
        {'file_type': 'pdf'}
    )

    for field_name, result in all_results.items():
        if result.extracted:
            if field_name == 'transactions':
                print(f"✓ {field_name}: {len(result.value)} transactions")
            else:
                print(f"✓ {field_name}: {result.value}")
        else:
            print(f"✗ {field_name}: Not extracted")

if __name__ == "__main__":
    asyncio.run(test())