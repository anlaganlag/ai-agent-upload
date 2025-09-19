"""
Final fix for opening balance extraction
"""

# The issue is that the pattern IS matching, but something in the flow is preventing it
# Let's trace through the exact code path

import re

# Read the adapter
with open('adapters/multilingual_adapter.py', 'r', encoding='utf-8') as f:
    content = f.read()

print("Analyzing opening balance extraction issue...")
print("=" * 60)

# Check if there's an issue with the field name mapping
if "'opening_balance':" in content:
    print("✓ Field mapping exists for 'opening_balance'")

# The issue might be in the value cleaning function
# Let's update it to better handle the opening balance case

print("\nApplying fix...")

# Find and update the _clean_value method to properly handle balance fields
old_clean_value = '''        elif 'amount' in field_name.lower() or 'total' in field_name.lower() or 'balance' in field_name.lower() or 'payment' in field_name.lower():
            # Extract numeric value
            value = re.sub(r'[^\d.,\-]', '', value)
            value = value.replace(',', '')
            try:
                return float(value) if value else None
            except:
                return value'''

new_clean_value = '''        elif 'amount' in field_name.lower() or 'total' in field_name.lower() or 'balance' in field_name.lower() or 'payment' in field_name.lower():
            # Extract numeric value
            value = re.sub(r'[^\d.,\-]', '', value)
            value = value.replace(',', '')
            try:
                numeric_val = float(value) if value else None
                # For opening balance, 0.0 is a valid value
                if field_name.lower() == 'opening_balance' and numeric_val == 0.0:
                    return 0.0
                return numeric_val
            except:
                return value'''

if old_clean_value in content:
    content = content.replace(old_clean_value, new_clean_value)
    print("✓ Updated value cleaning for balance fields")

# Also ensure the pattern search is case-insensitive for OPENING BALANCE
# Update the pattern to be more explicit
old_opening_patterns = '''                'patterns': [
                    # English patterns - more flexible spacing
                    r'OPENING\s+BALANCE\s+([\d,]+\.?\d*)',
                    r'OPENING BALANCE\s+([\d.,]+)',
                    r'(?:Opening\s+Balance|Previous\s+Balance)\s*:?\s*([\d,]+\.?\d*)',
                    r'(?:Balance\s+Forward|Balance\s+Brought\s+Forward)\s*:?\s*([\d,]+\.?\d*)','''

new_opening_patterns = '''                'patterns': [
                    # English patterns - more flexible spacing
                    r'OPENING\s+BALANCE\s+([\d,]+\.?\d*)',
                    r'OPENING BALANCE\s+([\d.,]+)',
                    r'(?:OPENING\s+BALANCE|Opening\s+Balance|Previous\s+Balance)\s*:?\s*([\d,]+\.?\d*)',
                    r'(?:Balance\s+Forward|Balance\s+Brought\s+Forward)\s*:?\s*([\d,]+\.?\d*)','''

if old_opening_patterns in content:
    content = content.replace(old_opening_patterns, new_opening_patterns)
    print("✓ Updated opening balance patterns")

# Save the updated file
with open('adapters/multilingual_adapter.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("✓ Saved updates to multilingual_adapter.py")

# Add debug logging to see what's happening
print("\nAdding debug version of extraction...")

debug_code = '''"""
Debug version to trace opening balance extraction
"""
import asyncio
import re
import pdfplumber
from io import BytesIO
from adapters.multilingual_adapter import MultilingualAdapter

async def debug_extraction():
    with open('statement.pdf', 'rb') as f:
        pdf_content = f.read()

    # First, manually check if pattern matches
    text = ""
    with pdfplumber.open(BytesIO(pdf_content)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\\n"

    print("Manual pattern test:")
    pattern = r'OPENING\\s+BALANCE\\s+([\\d,]+\\.?\\d*)'
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        print(f"✓ Manual match found: {match.group(1)}")
    else:
        print("✗ No manual match")

    # Now test with adapter
    print("\\nAdapter extraction:")
    adapter = MultilingualAdapter()

    # Test just opening_balance
    results = await adapter.extract(
        pdf_content,
        ['opening_balance'],
        {'file_type': 'pdf'}
    )

    result = results.get('opening_balance')
    if result:
        print(f"Extracted: {result.extracted}")
        print(f"Value: {result.value}")
        print(f"Error: {result.error}")
        print(f"Method: {result.method}")

if __name__ == "__main__":
    asyncio.run(debug_extraction())
'''

with open('debug_opening_balance_extraction.py', 'w') as f:
    f.write(debug_code)

print("✓ Created debug_opening_balance_extraction.py")
print("\n📌 Run 'python debug_opening_balance_extraction.py' to debug")