"""
Debug opening balance extraction
"""
import re
import pdfplumber
from io import BytesIO

pdf_path = "statement.pdf"

with open(pdf_path, 'rb') as f:
    pdf_content = f.read()

# Extract text
text = ""
with pdfplumber.open(BytesIO(pdf_content)) as pdf:
    for page in pdf.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"

print("Looking for OPENING BALANCE in text...")
print("-" * 40)

# Find all occurrences of "opening balance"
import re

# Find the line with opening balance
lines = text.split('\n')
for i, line in enumerate(lines):
    if 'OPENING' in line.upper() or 'BALANCE' in line.upper():
        print(f"Line {i}: {line}")

print("\n" + "=" * 40)
print("Testing patterns:")
print("-" * 40)

patterns = [
    r'OPENING\s+BALANCE\s+([\d,]+\.?\d*)',
    r'OPENING\s+BALANCE\s*:?\s*([\d,]+\.?\d*)',
    r'OPENING BALANCE\s+([\d.,]+)',
    r'OPENING BALANCE ([\d.,]+)',
    r'OPENING\s*BALANCE\s*([\d.,]+)',
]

for pattern in patterns:
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        print(f"✓ Pattern matched: {pattern}")
        print(f"  Value found: {match.group(1)}")
    else:
        print(f"✗ Pattern failed: {pattern}")

# Check exact string around OPENING BALANCE
idx = text.find('OPENING BALANCE')
if idx != -1:
    print(f"\n\nContext around 'OPENING BALANCE':")
    print(f"Before: '{text[max(0, idx-20):idx]}'")
    print(f"Match: 'OPENING BALANCE'")
    print(f"After: '{text[idx+15:idx+35]}'")

    # Get the full line
    start = text.rfind('\n', 0, idx) + 1
    end = text.find('\n', idx)
    if end == -1:
        end = len(text)
    full_line = text[start:end]
    print(f"\nFull line: '{full_line}'")

    # Check what's after OPENING BALANCE
    after_text = text[idx+15:].strip()
    print(f"\nText after 'OPENING BALANCE': '{after_text[:20]}'")

    # Try to extract the number
    first_word = after_text.split()[0] if after_text else ""
    print(f"First word after: '{first_word}'")