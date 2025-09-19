"""
Test bank statement extraction via API
使用API测试银行对账单提取
"""
import requests
import json

# API endpoint
url = "http://localhost:8000/extract/auto"

# Read the bank statement PDF
pdf_file = "statement.pdf"

print("=" * 60)
print("🏦 BANK STATEMENT EXTRACTION TEST")
print("=" * 60)
print(f"\n📄 Testing with file: {pdf_file}")

try:
    # Open and send the file
    with open(pdf_file, 'rb') as f:
        files = {'file': (pdf_file, f, 'application/pdf')}

        # Send request to auto extraction endpoint
        print("\n📤 Sending request to /extract/auto endpoint...")
        response = requests.post(url, files=files)

    if response.status_code == 200:
        result = response.json()

        print("\n✅ Extraction successful!")
        print("\n" + "=" * 60)
        print("📊 EXTRACTION RESULTS:")
        print("-" * 60)

        # Display fields
        if 'fields' in result:
            fields = result['fields']

            # Check specific fields we need
            required_fields = [
                'card_account_number',  # 卡账号
                'statement_period',      # 对账期间
                'opening_balance',       # 期初余额
                'closing_balance',       # 期末余额
                'transactions'           # 交易明细
            ]

            print("\n🔍 Required Fields Status:")
            print("-" * 40)

            extracted_count = 0
            for field_name in required_fields:
                if field_name in fields:
                    field_data = fields[field_name]
                    if field_data.get('extracted'):
                        extracted_count += 1
                        value = field_data.get('value')

                        # Format output based on field type
                        if field_name == 'transactions' and isinstance(value, list):
                            print(f"✓ {field_name}: {len(value)} transactions")
                            # Show transaction details
                            total_amount = 0
                            for i, trans in enumerate(value[:5], 1):
                                date = trans.get('post_date', trans.get('date', 'N/A'))
                                desc = trans.get('description', 'N/A')
                                amount = trans.get('amount', 0)
                                total_amount += amount
                                print(f"    {i}. {date}: {desc} = {amount}")
                            if len(value) > 5:
                                print(f"    ... and {len(value)-5} more")
                            print(f"    Total transactions: {total_amount:.2f}")
                        else:
                            print(f"✓ {field_name}: {value}")
                    else:
                        print(f"✗ {field_name}: Not extracted")
                        if field_data.get('error'):
                            print(f"    Error: {field_data['error']}")
                else:
                    print(f"✗ {field_name}: Not in response")

            # Calculate closing balance if not present but we have data
            if 'closing_balance' in fields and not fields['closing_balance'].get('extracted'):
                if ('opening_balance' in fields and fields['opening_balance'].get('extracted') and
                    'transactions' in fields and fields['transactions'].get('extracted')):

                    opening = fields['opening_balance'].get('value', 0)
                    transactions = fields['transactions'].get('value', [])
                    total_trans = sum(t.get('amount', 0) for t in transactions)
                    calculated_closing = opening + total_trans

                    print(f"\n💡 Calculated closing balance: {calculated_closing:.2f}")
                    print(f"   (Opening: {opening} + Transactions: {total_trans:.2f})")

            print(f"\n📈 Success Rate: {extracted_count}/{len(required_fields)} ({(extracted_count/len(required_fields))*100:.0f}%)")

        # Display summary
        if 'summary' in result:
            summary = result['summary']
            print("\n📊 Overall Summary:")
            print(f"  - Total fields: {summary.get('total_fields', 0)}")
            print(f"  - Extracted fields: {summary.get('extracted_fields', 0)}")
            print(f"  - Extraction rate: {summary.get('extraction_rate', 0)*100:.0f}%")
            print(f"  - Average confidence: {summary.get('avg_confidence', 0):.2f}")

        # Display metadata
        if 'metadata' in result:
            metadata = result['metadata']
            print("\n⚙️ Processing Info:")
            print(f"  - Processing time: {metadata.get('processing_time_ms', 0):.0f}ms")
            print(f"  - Methods used: {', '.join(metadata.get('methods_used', []))}")

        # Save results
        output_file = "api_extraction_results.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n💾 Full results saved to: {output_file}")

    else:
        print(f"\n❌ API request failed with status code: {response.status_code}")
        print(f"Error: {response.text}")

except FileNotFoundError:
    print(f"\n❌ Error: File '{pdf_file}' not found")
    print("Please ensure the bank statement PDF is in the current directory")

except requests.exceptions.ConnectionError:
    print("\n❌ Error: Cannot connect to API server")
    print("Please ensure the API server is running:")
    print("  python -m uvicorn api.main:app --reload")

except Exception as e:
    print(f"\n❌ Error: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)