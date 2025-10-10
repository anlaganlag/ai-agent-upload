# HSBC Anas Statement Extraction Analysis

## PDF Information
- **File**: `statement/2025-04-18_Statement_hsbc_anas.pdf`
- **Pages**: 7
- **Format**: HSBC UK Personal Bank Statement

## Difficulties and Bottlenecks Identified

### 1. Account Summary Fields ✅ **SOLVED**

**Problem**:
- Field names have NO spaces: `OpeningBalance`, `ClosingBalance`, `ArrangedOverdraftLimit`
- Currency symbol attached directly: `£1,526.42`
- Original regex patterns expected spaces: `Opening\s+Balance`

**Solution**:
- Added HSBC-specific patterns to [multilingual_adapter.py](adapters/multilingual_adapter.py):
  - Line 176: `r'OpeningBalance\s+[£$€]?\s*([\d,]+\.?\d*)'`
  - Line 197: `r'ClosingBalance\s+[£$€]?\s*([\d,]+\.?\d*)'`
  - Line 332: `r'ArrangedOverdraftLimit\s+[£$€]?\s*([\d,]+\.?\d*)'`

**Result**: ✅ All Account Summary fields can now be extracted

### 2. Table Structure ⚠️ **CRITICAL ISSUE**

**Problem**:
- pdfplumber `extract_tables()` returns **0 tables** on all pages
- PDF uses text positioning, not actual table structure
- Text appears as table due to spacing, but has no table borders/cells

**Evidence**:
```
Date Payment type and details £Paid out £Paid in £Balance
18 Mar 25 BALANCEBROUGHTFORWARD . 1,526.42
19 Mar 25 VIS DELIVEROO
LONDON 31.94 1,494.48
```

**Impact**: Cannot use existing table extraction methods

**Solution**: Implement custom text-based transaction parser (see Section 3)

### 3. Transaction Format **COMPLEX**

**Format Characteristics**:

1. **Date-Based Line Structure**:
   - Each transaction starts with: `DD MMM YY` (e.g., `18 Mar 25`)
   - Continuation lines have NO date prefix

2. **Transaction Types**:
   - `VIS` = Visa card payment
   - `CR` = Credit (money in)
   - `BP` = Bill Payment / Bank Payment
   - `DR` = Direct Debit
   - `ATM` = ATM withdrawal
   - `DD` = Direct Debit
   - `SO` = Standing Order
   - `TFR` = Transfer
   - `)))` = Contactless payment
   - `BALANCE` = Balance markers (BROUGHT FORWARD, CARRIED FORWARD)

3. **Multi-line Transactions**:
   - Single transaction can span 2-6 lines
   - Example:
     ```
     20 Mar 25 CR GHANA INT BANK              9,167.27
               BP  Hill House
                   RayanBourani               2,200.00
     ```
   - This is ONE date (20 Mar 25) with MULTIPLE sub-transactions

4. **Column Layout** (space-separated):
   - Column 1: Date (if new transaction)
   - Column 2: Type + Description
   - Column 3: Paid Out amount (right-aligned)
   - Column 4: Paid In amount (right-aligned)
   - Column 5: Balance (right-aligned)

5. **Amount Positioning**:
   - Amounts are space-aligned, not fixed columns
   - Empty columns are just spaces
   - Example: `DELIVEROO LONDON 31.94 1,494.48` (no paid_in, so only 2 amounts)

### 4. Special Cases

**Balance Brought Forward**:
```
18 Mar 25 BALANCEBROUGHTFORWARD . 1,526.42
```
- No transaction type
- `.` in paid_out column
- Only balance value

**Balance Carried Forward**:
```
BALANCECARRIEDFORWARD 4,643.79
```
- Marks end of transaction page
- Should NOT be counted as transaction

**Multiple Debits on Same Date**:
```
20 Mar 25 CR  GHANA INT BANK                              9,167.27
          BP  Hill House
              RayanBourani               2,200.00
          DR  O1VFYWGV
              RBV20035EA791QRK
              LANA ALMALK I
              0000001.25026800             559.88
          DR  O1VFYWGV
              RBV20035EA791QRK
              PAYMENT CHARGE                  5.00
          BP  LANA AL MALKI UK
              Husband                       500.00
```

This is ONE date with 5 sub-transactions:
1. CR (Credit In): £9,167.27
2. BP (Payment Out): £2,200.00
3. DR (Debit Out): £559.88 (with long reference number)
4. DR (Charge): £5.00
5. BP (Payment Out): £500.00

## Extraction Strategy

### Account Summary Fields
✅ **Status**: Implemented and tested

Use regex pattern matching in `multilingual_adapter.py`:
- OpeningBalance → `£1,526.42`
- Payments In → `£31,224.36`
- Payments Out → `£29,330.34`
- ClosingBalance → `£3,420.44`
- ArrangedOverdraftLimit → `£300.00`

### Transaction Parsing
⚠️ **Status**: In Progress

Need to implement specialized HSBC text-layout parser:

1. **Split by Date Lines**:
   - Identify lines starting with `DD MMM YY` pattern
   - Group all continuation lines until next date

2. **Parse Sub-Transactions**:
   - Within each date group, identify sub-transaction markers (CR, BP, DR, etc.)
   - Extract amounts associated with each sub-transaction

3. **Column Position Analysis**:
   - Detect column boundaries by analyzing header positions
   - Use position-based extraction for amounts

4. **Amount Classification**:
   - Use transaction type to determine paid_in vs paid_out
   - CR → paid_in
   - All others → paid_out (unless explicitly marked)

## Expected Results (from User Image)

**Account Summary**:
- Opening Balance: £1,526.42 ✅
- Payments In: £31,224.36 ✅
- Payments Out: £29,330.34 ⚠️ (need accurate transaction parsing)
- Closing Balance: £3,420.44 ✅
- Arranged Overdraft Limit: £300.00 ✅

**Transactions**:
- Current parser found: 23 transactions
- Total Paid Out: £25,531.11 (should be £29,330.34)
- Total Paid In: £0.00 (should be £31,224.36)

**Gap**: Missing ~£3,800 in paid_out and all of paid_in (£31,224)

## Next Steps

1. ✅ Fix Account Summary regex patterns → **DONE**
2. ⚠️ Implement accurate sub-transaction parser → **IN PROGRESS**
3. ❌ Integrate into `multilingual_adapter.py` → **TODO**
4. ❌ Test full extraction against user image → **TODO**
5. ❌ Handle all 7 pages of PDF → **TODO**

## Technical Notes

- **pdfplumber limitation**: Cannot detect tables in text-positioned layouts
- **Text extraction**: Works perfectly - all text is available
- **Date format**: `DD MMM YY` (e.g., `18 Mar 25`)
- **Amount format**: `£#,###.##` with thousands separator
- **Encoding**: Standard UTF-8, no special characters
- **Multi-page**: Transactions continue across pages - need to merge all pages

## Recommendation

Implement a two-phase parser:

**Phase 1**: Parse by date-lines to group transactions
**Phase 2**: Within each date group, identify sub-transactions by type markers (CR, BP, DR)

This will accurately capture the complex transaction structure and match the expected totals.
