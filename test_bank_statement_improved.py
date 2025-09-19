"""
Test script for improved bank statement extraction
测试改进的银行对账单提取功能
"""
import asyncio
import json
from adapters.multilingual_adapter import MultilingualAdapter
import pdfplumber
from io import BytesIO

async def test_bank_statement():
    """Test bank statement extraction with all fields"""

    # Read the bank statement PDF
    pdf_path = "statement.pdf"  # The file you mentioned

    try:
        with open(pdf_path, 'rb') as f:
            pdf_content = f.read()

        print(f"✅ Read PDF file: {pdf_path}")
        print("=" * 50)

        # First, extract text to see what we're working with
        print("📄 Extracting text content...")
        with pdfplumber.open(BytesIO(pdf_content)) as pdf:
            for page_num, page in enumerate(pdf.pages):
                text = page.extract_text()
                if text:
                    print(f"\n--- Page {page_num + 1} Text (first 500 chars) ---")
                    print(text[:500])
                    print("...")

        print("\n" + "=" * 50)

        # Initialize multilingual adapter
        adapter = MultilingualAdapter()

        # Fields to extract - all 4 required fields plus transactions
        fields = [
            'card_account_number',  # 卡账号
            'statement_period',     # 对账期间
            'opening_balance',      # 期初余额
            'closing_balance',      # 期末余额
            'transactions'          # 交易明细
        ]

        print("🔍 Extracting fields:")
        for field in fields:
            print(f"  - {field}")
        print()

        # Extract with PDF file type to enable transaction extraction
        results = await adapter.extract(
            pdf_content,
            fields,
            {'file_type': 'pdf'}  # Important for transaction extraction
        )

        # Display results
        print("📊 Extraction Results:")
        print("=" * 50)

        for field_name, result in results.items():
            print(f"\n📌 {field_name}:")
            print(f"  ✓ Extracted: {result.extracted}")

            if result.extracted:
                if field_name == 'transactions' and isinstance(result.value, list):
                    print(f"  ✓ Value: {len(result.value)} transactions found")
                    for i, trans in enumerate(result.value[:5], 1):  # Show first 5
                        print(f"    Transaction {i}:")
                        print(f"      Date: {trans.get('post_date', trans.get('date', 'N/A'))}")
                        print(f"      Description: {trans.get('description', 'N/A')}")
                        print(f"      Amount: {trans.get('amount', 'N/A')}")
                    if len(result.value) > 5:
                        print(f"    ... and {len(result.value) - 5} more transactions")
                else:
                    print(f"  ✓ Value: {result.value}")

                print(f"  ✓ Confidence: {result.confidence:.2f}")
                print(f"  ✓ Method: {result.method}")
            else:
                print(f"  ✗ Error: {result.error}")

        # Summary statistics
        extracted_count = sum(1 for r in results.values() if r.extracted)
        total_count = len(results)

        print("\n" + "=" * 50)
        print("📈 Summary:")
        print(f"  Total fields: {total_count}")
        print(f"  Successfully extracted: {extracted_count}")
        print(f"  Success rate: {(extracted_count/total_count)*100:.1f}%")

        # Special check for closing balance calculation
        if not results['closing_balance'].extracted and results['opening_balance'].extracted and results['transactions'].extracted:
            print("\n💡 Note: Closing balance can be calculated from opening balance + transactions")
            opening = float(results['opening_balance'].value) if results['opening_balance'].value else 0
            total_trans = sum(t.get('amount', 0) for t in results['transactions'].value)
            calculated_closing = opening + total_trans
            print(f"  Calculated closing balance: {calculated_closing:.2f}")

        # Save results to JSON
        output_file = "bank_statement_extraction_results.json"

        # Convert results to serializable format
        json_results = {}
        for field_name, result in results.items():
            json_results[field_name] = {
                'extracted': result.extracted,
                'value': result.value,
                'confidence': result.confidence,
                'method': result.method,
                'error': result.error
            }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(json_results, f, ensure_ascii=False, indent=2)

        print(f"\n💾 Results saved to: {output_file}")

    except FileNotFoundError:
        print(f"❌ Error: Could not find file '{pdf_path}'")
        print("Please ensure the bank statement PDF is in the current directory")
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_bank_statement())