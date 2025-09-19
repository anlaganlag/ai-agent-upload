#!/usr/bin/env python
"""
Test bank statement transaction extraction
测试银行对账单交易提取
"""
import asyncio
import httpx
import json

API_URL = "http://localhost:8000"

async def test_bank_statement():
    """Test extracting transactions from bank statement PDF"""

    async with httpx.AsyncClient(timeout=60.0) as client:
        # Test with statement.pdf
        pdf_file = "statement.pdf"

        print(f"Testing bank statement extraction: {pdf_file}")
        print("=" * 60)

        try:
            with open(pdf_file, 'rb') as f:
                files = {'file': (pdf_file, f, 'application/pdf')}

                # Use the auto extraction endpoint
                response = await client.post(
                    f"{API_URL}/extract/auto",
                    files=files
                )

                print(f"Status Code: {response.status_code}")

                if response.status_code == 200:
                    result = response.json()

                    print(f"\n✅ Success: {result['success']}")

                    # Display metadata
                    if 'metadata' in result:
                        print(f"\n📊 Metadata:")
                        print(f"  Processing time: {result['metadata'].get('processing_time_ms')}ms")
                        print(f"  Methods used: {result['metadata'].get('methods_used')}")

                    # Display extracted fields
                    print(f"\n📝 Extracted Fields:")
                    fields = result.get('fields', {})

                    for field_name, field_data in fields.items():
                        if field_name == 'transactions':
                            # Special handling for transactions
                            transactions = field_data.get('value')
                            if transactions:
                                print(f"\n  💳 Transactions ({len(transactions)} found):")
                                print("  " + "-" * 50)

                                total_amount = 0
                                for idx, trans in enumerate(transactions, 1):
                                    print(f"  {idx}. Date: {trans.get('post_date', trans.get('date', 'N/A'))}")
                                    print(f"     Description: {trans.get('description', 'N/A')}")
                                    print(f"     Amount: {trans.get('amount', 0):.2f}")
                                    print()

                                    # Sum up amounts
                                    amount = trans.get('amount', 0)
                                    if amount:
                                        total_amount += float(amount)

                                print(f"  Total of all transactions: {total_amount:.2f}")
                            else:
                                print(f"  {field_name}: No transactions found")
                        else:
                            # Regular field display
                            value = field_data.get('value')
                            if value:
                                print(f"  • {field_name}: {value}")

                    # Display summary
                    if 'summary' in result:
                        summary = result['summary']
                        print(f"\n📈 Summary:")
                        print(f"  Fields extracted: {summary.get('extracted_fields')}/{summary.get('total_fields')}")
                        print(f"  Extraction rate: {summary.get('extraction_rate')*100:.1f}%")

                    # Save full response
                    with open('bank_statement_result.json', 'w', encoding='utf-8') as out:
                        json.dump(result, out, indent=2, ensure_ascii=False)
                    print(f"\n💾 Full response saved to bank_statement_result.json")

                else:
                    print(f"\n❌ Error: {response.status_code}")
                    print(f"Response: {response.text}")

        except FileNotFoundError:
            print(f"❌ File not found: {pdf_file}")
            print("Please make sure statement.pdf is in the current directory")
        except Exception as e:
            print(f"❌ Error: {str(e)}")

async def test_direct_extraction():
    """Test direct extraction using pdfplumber"""
    import pdfplumber
    from adapters.multilingual_adapter import MultilingualAdapter

    print("\n" + "=" * 60)
    print("Testing direct PDF extraction with pdfplumber")
    print("=" * 60)

    try:
        # Read PDF with pdfplumber
        with open("statement.pdf", 'rb') as f:
            pdf_bytes = f.read()

        # Test multilingual adapter directly
        adapter = MultilingualAdapter()

        # Extract with transactions field
        results = await adapter.extract(
            pdf_bytes,
            ['card_account_number', 'statement_period', 'opening_balance', 'transactions'],
            {'file_type': 'pdf'}
        )

        print("\n📊 Direct extraction results:")
        for field, result in results.items():
            if field == 'transactions' and result.value:
                print(f"\n  {field}:")
                for trans in result.value:
                    print(f"    - {trans}")
            else:
                print(f"  {field}: {result.value if result.extracted else 'Not found'}")

    except Exception as e:
        print(f"❌ Direct extraction error: {str(e)}")
        import traceback
        traceback.print_exc()

async def main():
    """Run all tests"""
    print("🏦 Bank Statement Transaction Extraction Test")
    print("=" * 60)

    # Test 1: Via API
    await test_bank_statement()

    # Test 2: Direct extraction
    await test_direct_extraction()

if __name__ == "__main__":
    asyncio.run(main())