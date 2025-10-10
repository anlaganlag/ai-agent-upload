# Debit/Credit Transaction Extraction - Implementation Summary

## Overview
Successfully implemented debit/credit column separation for bank statement transaction extraction.

## Changes Made

### 1. Enhanced Column Detection ([multilingual_adapter.py:787-794](adapters/multilingual_adapter.py#L787-L794))
Added detection for additional columns:
- **Type column**: Transaction type (e.g., "Direct Deposit", "POS Purchase")
- **Debit column**: Debit amounts (withdrawals, payments, charges)
- **Credit column**: Credit amounts (deposits, refunds, interest)
- **Balance column**: Running balance after each transaction

Supported multilingual keywords:
- English: `debit`, `credit`, `type`, `balance`, `paid out`, `paid in`
- Arabic: `مدين` (debit), `دائن` (credit), `الرصيد` (balance)

### 2. Modified Transaction Parsing ([multilingual_adapter.py:804-852](adapters/multilingual_adapter.py#L804-L852))
Updated `_parse_transaction_table()` to extract:
- Date
- Description
- **Type** (new)
- **Debit** (new)
- **Credit** (new)
- **Balance** (new)
- Amount (fallback for statements without debit/credit separation)

### 3. Backward Compatibility
The implementation maintains backward compatibility:
- Statements with separate debit/credit columns: Extracts both fields
- Statements with single amount column: Falls back to `amount` field
- Works with existing HSBC and Emirates Islamic formats

## Transaction Data Structure

### New Format (with debit/credit)
```json
{
  "date": "2025-01-03",
  "description": "Mall of Emirates",
  "type": "POS Purchase",
  "debit": 450.75,
  "credit": null,
  "balance": 13299.25
}
```

### Legacy Format (amount only)
```json
{
  "date": "2025-01-03",
  "description": "Mall of Emirates",
  "amount": 450.75
}
```

## Test Results

### Standard Format Test
✅ **9 transactions extracted successfully**

| Date       | Description           | Type            | Debit    | Credit   | Balance   |
|------------|-----------------------|-----------------|----------|----------|-----------|
| 2025-01-02 | Salary Transfer       | Direct Deposit  | -        | 8,500.00 | 13,750.00 |
| 2025-01-03 | Mall of Emirates      | POS Purchase    | 450.75   | -        | 13,299.25 |
| 2025-01-05 | ADCB ATM Withdrawal   | ATM Withdrawal  | 500.00   | -        | 12,799.25 |
| 2025-01-07 | Etisalat Bill Payment | Online Payment  | 299.00   | -        | 12,500.25 |
| 2025-01-10 | Carrefour Hypermarket | POS Purchase    | 234.50   | -        | 12,265.75 |
| 2025-01-15 | Rent Transfer         | Standing Order  | 4,500.00 | -        | 7,765.75  |
| 2025-01-20 | ENOC Petrol Station   | POS Purchase    | 180.25   | -        | 7,585.50  |
| 2025-01-25 | Interest Credit       | Interest        | -        | 45.30    | 7,630.80  |
| 2025-01-30 | Dubai Municipality    | Direct Debit    | 125.00   | -        | 7,505.80  |

**Summary:**
- Total Debits: 6,289.50
- Total Credits: 8,545.30
- Net Change: +2,255.80

## Usage

### API Extraction
```python
from adapters.multilingual_adapter import MultilingualAdapter

adapter = MultilingualAdapter()

fields = ['transactions', 'opening_balance', 'closing_balance']
options = {'file_type': 'pdf'}

results = await adapter.extract(pdf_content, fields, options)
transactions = results['transactions'].value

# Access debit/credit fields
for txn in transactions:
    date = txn.get('date')
    description = txn.get('description')
    debit = txn.get('debit')  # Will be None if not a debit
    credit = txn.get('credit')  # Will be None if not a credit
    balance = txn.get('balance')
```

### Testing
Run the test scripts:
```bash
# Test with standard format
python test_standard_format.py

# Test with actual PDF (if available)
python test_debit_credit.py
```

## Supported Formats

### ✅ Fully Supported
- Standard bank statements with Date, Description, Type, Debit, Credit, Balance columns
- HSBC statements (text-based format with paid_out/paid_in)
- Emirates Islamic statements (merged cell format)

### 🔄 Partial Support
- Statements with only single "Amount" column (uses fallback)
- Statements without balance column (balance field will be None)

## Benefits

1. **Accurate Financial Tracking**: Clear distinction between income and expenses
2. **Better Analysis**: Easier to calculate totals, net changes, and categorize transactions
3. **Multilingual Support**: Works with English, Arabic, and other languages
4. **Flexible Structure**: Adapts to different bank statement formats
5. **Backward Compatible**: Doesn't break existing functionality

## Files Modified
- [adapters/multilingual_adapter.py](adapters/multilingual_adapter.py) - Core extraction logic

## Test Files Created
- [test_standard_format.py](test_standard_format.py) - Mock table test
- [test_debit_credit.py](test_debit_credit.py) - PDF extraction test
- [standard_format_test_result.json](standard_format_test_result.json) - Sample output
