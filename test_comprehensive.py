"""
Comprehensive test for bank statement extraction
"""
import asyncio
import json
from adapters.multilingual_adapter import MultilingualAdapter

async def test_extraction():
    # Read the bank statement
    with open('statement.pdf', 'rb') as f:
        pdf_content = f.read()

    adapter = MultilingualAdapter()

    # Extract all fields
    fields = [
        'card_account_number',
        'statement_period',
        'opening_balance',
        'closing_balance',
        'transactions'
    ]

    print("🏦 BANK STATEMENT EXTRACTION TEST")
    print("=" * 60)

    results = await adapter.extract(
        pdf_content,
        fields,
        {'file_type': 'pdf'}
    )

    # Check results
    print("\n📊 Extraction Results:")
    print("-" * 40)

    success_count = 0
    for field_name, result in results.items():
        if result.extracted:
            success_count += 1
            if field_name == 'transactions':
                print(f"✓ {field_name}: {len(result.value)} transactions")
                total = sum(t.get('amount', 0) for t in result.value)
                print(f"    Total amount: {total:.2f}")
            else:
                print(f"✓ {field_name}: {result.value}")
        else:
            print(f"✗ {field_name}: Not extracted")

    print(f"\n📈 Success Rate: {success_count}/{len(fields)} ({(success_count/len(fields))*100:.0f}%)")

    # Validate values
    print("\n✅ Validation:")
    print("-" * 40)

    expected = {
        'card_account_number': '4421 XXXX XXXX 8624',
        'statement_period': 'From: 5th Aug 2025',  # Partial match
        'opening_balance': 0.0,
        'closing_balance': 1297.20,  # The correct closing balance
        'transactions': 5  # Number of transactions
    }

    for field, expected_value in expected.items():
        actual = results.get(field)
        if actual and actual.extracted:
            if field == 'transactions':
                if len(actual.value) == expected_value:
                    print(f"✓ {field}: Correct count")
                else:
                    print(f"⚠ {field}: Expected {expected_value}, got {len(actual.value)}")
            elif field == 'statement_period':
                if expected_value in str(actual.value):
                    print(f"✓ {field}: Contains expected text")
                else:
                    print(f"⚠ {field}: Expected to contain '{expected_value}', got '{actual.value}'")
            elif field == 'closing_balance':
                # Check if calculated or extracted closing balance matches
                if abs(float(actual.value) - expected_value) < 0.01:
                    print(f"✓ {field}: Correct value")
                else:
                    # Try calculating from transactions
                    opening = results.get('opening_balance')
                    trans = results.get('transactions')
                    if opening and opening.extracted and trans and trans.extracted:
                        calculated = float(opening.value) + sum(t.get('amount', 0) for t in trans.value)
                        if abs(calculated - expected_value) < 0.01:
                            print(f"✓ {field}: Can be calculated correctly ({calculated:.2f})")
                        else:
                            print(f"⚠ {field}: Expected {expected_value}, got {actual.value}")
                    else:
                        print(f"⚠ {field}: Expected {expected_value}, got {actual.value}")
            else:
                if str(actual.value) == str(expected_value):
                    print(f"✓ {field}: Correct value")
                else:
                    print(f"⚠ {field}: Expected {expected_value}, got {actual.value}")

    # Save results
    output = {
        field: {
            'extracted': result.extracted,
            'value': result.value if not isinstance(result.value, list) else len(result.value),
            'confidence': result.confidence
        }
        for field, result in results.items()
    }

    with open('final_test_results.json', 'w') as f:
        json.dump(output, f, indent=2)

    print("\n💾 Results saved to final_test_results.json")

if __name__ == "__main__":
    asyncio.run(test_extraction())
