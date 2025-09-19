"""
Debug pattern matching in multilingual adapter
"""
import re
import pdfplumber
from io import BytesIO

pdf_path = "statement.pdf"

with open(pdf_path, 'rb') as f:
    pdf_content = f.read()

# Extract text exactly as the multilingual adapter does
text = ""
with pdfplumber.open(BytesIO(pdf_content)) as pdf:
    for page in pdf.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"

print("Testing OPENING BALANCE patterns from multilingual adapter:")
print("=" * 60)

# Exact patterns from multilingual adapter
patterns = [
    r'OPENING\s+BALANCE\s+([\d,]+\.?\d*)',
    r'OPENING BALANCE\s+([\d.,]+)',
    r'(?:Opening\s+Balance|Previous\s+Balance)\s*:?\s*([\d,]+\.?\d*)',
    r'(?:Balance\s+Forward|Balance\s+Brought\s+Forward)\s*:?\s*([\d,]+\.?\d*)',
]

for i, pattern in enumerate(patterns, 1):
    print(f"\nPattern {i}: {pattern}")
    try:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            print(f"  ✓ MATCHED: '{match.group(0)}'")
            print(f"  ✓ Captured value: '{match.group(1)}'")
        else:
            print(f"  ✗ No match")
    except Exception as e:
        print(f"  ✗ Error: {e}")

# Check what's around OPENING BALANCE
print("\n" + "=" * 60)
print("Text around OPENING BALANCE:")
idx = text.find('OPENING BALANCE')
if idx != -1:
    snippet = text[max(0, idx-50):idx+100]
    print(repr(snippet))

# Test label-based extraction
print("\n" + "=" * 60)
print("Testing label-based extraction (as adapter does):")

labels = ['OPENING BALANCE', 'Opening Balance', 'Previous Balance', 'Balance Forward']

for label in labels:
    # This is how the multilingual adapter does it
    label_pattern = re.escape(label)
    pattern = rf'{label_pattern}\s*:?\s*([^\n]+)'
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if match:
        print(f"✓ Label '{label}' matched: {match.group(1).strip()}")
        # Try to clean the value
        value = match.group(1).strip()
        # Extract numeric value
        value = re.sub(r'[^\d.,\-]', '', value)
        value = value.replace(',', '')
        try:
            numeric_value = float(value) if value else None
            print(f"  Numeric value: {numeric_value}")
        except:
            print(f"  Could not convert to number: {value}")

# Test closing balance patterns
print("\n" + "=" * 60)
print("Testing CLOSING BALANCE patterns:")

closing_patterns = [
    r'Total\s+Payment\s+Due\s+[^\d]*([\d,]+\.?\d*)',
    r'Current\s+Balance\s+\(AED\)\s*[\n\s]*([\d,]+\.?\d*)',
]

for pattern in closing_patterns:
    print(f"\nPattern: {pattern}")
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if match:
        print(f"  ✓ MATCHED: '{match.group(0)}'")
        print(f"  ✓ Captured value: '{match.group(1)}'")
    else:
        print(f"  ✗ No match")

# Find the actual closing balance line
print("\n" + "=" * 60)
print("Looking for the actual closing balance (1297.20):")
lines = text.split('\n')
for i, line in enumerate(lines):
    if '1297.20' in line:
        print(f"Line {i}: {line}")
    if 'Total Payment Due' in line:
        print(f"Line {i}: {line}")
        if i + 1 < len(lines):
            print(f"Next line: {lines[i+1]}")