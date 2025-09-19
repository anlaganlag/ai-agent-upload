"""
Final test for bank statement extraction with correct patterns
"""
import asyncio
import json
import re
import pdfplumber
from io import BytesIO

async def test_extraction():
    """Test extraction with correct patterns"""

    pdf_path = "statement.pdf"

    try:
        with open(pdf_path, 'rb') as f:
            pdf_content = f.read()

        print("✅ Reading bank statement PDF...")
        print("=" * 60)

        # Extract text using pdfplumber first
        all_text = ""
        with pdfplumber.open(BytesIO(pdf_content)) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    all_text += text + "\n"

        print("📄 Extracted text from PDF successfully")
        print("\n🔍 Extracting fields manually with correct patterns:")
        print("-" * 60)

        results = {}

        # 1. Card Account Number
        print("\n1. Card Account Number (卡账号):")
        # Pattern: "Card Account Number.: 4421 XXXX XXXX 8624"
        card_pattern = r'Card\s+Account\s+Number\.?:?\s*(4421\s+[X]+\s+[X]+\s+\d{4})'
        match = re.search(card_pattern, all_text, re.IGNORECASE)
        if match:
            card_number = match.group(1)
            print(f"   ✓ Found: {card_number}")
            results['card_account_number'] = card_number
        else:
            # Try alternative pattern
            alt_pattern = r'(4421\s+XXXX\s+XXXX\s+8624)'
            match = re.search(alt_pattern, all_text)
            if match:
                card_number = match.group(1)
                print(f"   ✓ Found: {card_number}")
                results['card_account_number'] = card_number
            else:
                print(f"   ✗ Not found")
                results['card_account_number'] = None

        # 2. Statement Period (对账期间)
        print("\n2. Statement Period (对账期间):")
        # Pattern: "From:5th Aug 2025" ... "To:10th Aug 2025"
        period_pattern = r'From:([^\n]+)\s+[^\n]*\s*To:([^\n]+)'
        match = re.search(period_pattern, all_text, re.IGNORECASE | re.DOTALL)
        if match:
            from_date = match.group(1).strip()
            to_date = match.group(2).strip()
            statement_period = f"From: {from_date} To: {to_date}"
            print(f"   ✓ Found: {statement_period}")
            results['statement_period'] = statement_period
        else:
            print(f"   ✗ Not found")
            results['statement_period'] = None

        # 3. Opening Balance (期初余额)
        print("\n3. Opening Balance (期初余额):")
        # Pattern: "OPENING BALANCE 0.00"
        opening_pattern = r'OPENING\s+BALANCE\s+([\d.,]+)'
        match = re.search(opening_pattern, all_text, re.IGNORECASE)
        if match:
            opening_balance = float(match.group(1).replace(',', ''))
            print(f"   ✓ Found: {opening_balance}")
            results['opening_balance'] = opening_balance
        else:
            print(f"   ✗ Not found")
            results['opening_balance'] = None

        # 4. Extract transactions
        print("\n4. Transactions (交易明细):")
        transactions = []

        # Pattern for transaction lines like: "06 AUG 06 AUG ANNUAL MEMBERSHIP FEE 999.00"
        trans_pattern = r'(\d{2}\s+\w{3})\s+\d{2}\s+\w{3}\s+([A-Z][^\d]+?)\s+([\d.,]+)$'

        for match in re.finditer(trans_pattern, all_text, re.MULTILINE):
            date = match.group(1)
            desc = match.group(2).strip()
            amount = float(match.group(3).replace(',', ''))

            transactions.append({
                'date': date,
                'description': desc,
                'amount': amount
            })

        if transactions:
            print(f"   ✓ Found {len(transactions)} transactions:")
            for trans in transactions:
                print(f"      - {trans['date']}: {trans['description']} = {trans['amount']}")
            results['transactions'] = transactions
        else:
            print(f"   ✗ No transactions found")
            results['transactions'] = []

        # 5. Calculate Closing Balance (期末余额)
        print("\n5. Closing Balance (期末余额):")
        if results['opening_balance'] is not None and results['transactions']:
            total_transactions = sum(t['amount'] for t in results['transactions'])
            closing_balance = results['opening_balance'] + total_transactions
            print(f"   ✓ Calculated: {closing_balance:.2f}")
            print(f"      (Opening: {results['opening_balance']} + Transactions: {total_transactions:.2f})")
            results['closing_balance'] = closing_balance
        else:
            # Try to find it directly in the document
            # Look for "Total Payment Due" or similar
            closing_pattern = r'Total\s+Payment\s+Due[^0-9]+([\d.,]+)'
            match = re.search(closing_pattern, all_text, re.IGNORECASE)
            if match:
                closing_balance = float(match.group(1).replace(',', ''))
                print(f"   ✓ Found in document: {closing_balance}")
                results['closing_balance'] = closing_balance
            else:
                print(f"   ✗ Cannot calculate (missing opening balance or transactions)")
                results['closing_balance'] = None

        # Summary
        print("\n" + "=" * 60)
        print("📊 EXTRACTION SUMMARY:")
        print("-" * 60)

        success_count = sum(1 for v in results.values() if v is not None)
        total_count = len(results)

        for field, value in results.items():
            status = "✓" if value is not None else "✗"
            if field == 'transactions' and value:
                print(f"{status} {field}: {len(value)} transactions")
            else:
                print(f"{status} {field}: {value}")

        print(f"\nSuccess Rate: {success_count}/{total_count} ({(success_count/total_count)*100:.0f}%)")

        # Save results
        output_file = "final_extraction_results.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"\n💾 Results saved to: {output_file}")

        # Now test with the actual multilingual adapter
        print("\n" + "=" * 60)
        print("🔄 Testing with MultilingualAdapter:")
        print("-" * 60)

        from adapters.multilingual_adapter import MultilingualAdapter
        adapter = MultilingualAdapter()

        fields = [
            'card_account_number',
            'statement_period',
            'opening_balance',
            'closing_balance',
            'transactions'
        ]

        # Convert text to bytes for the adapter
        text_bytes = all_text.encode('utf-8')

        # Extract using adapter
        adapter_results = await adapter.extract(
            pdf_content,  # Use PDF content for transaction extraction
            fields,
            {'file_type': 'pdf'}
        )

        print("\nAdapter Results:")
        for field_name, result in adapter_results.items():
            if result.extracted:
                if field_name == 'transactions' and isinstance(result.value, list):
                    print(f"✓ {field_name}: {len(result.value)} transactions extracted")
                else:
                    print(f"✓ {field_name}: {result.value}")
            else:
                print(f"✗ {field_name}: Not extracted")

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_extraction())