"""
Debug script to understand PDF text extraction
"""
import pdfplumber
from io import BytesIO

pdf_path = "statement.pdf"

with open(pdf_path, 'rb') as f:
    pdf_content = f.read()

# Extract text using pdfplumber
print("=" * 60)
print("PDFPLUMBER TEXT EXTRACTION:")
print("=" * 60)

with pdfplumber.open(BytesIO(pdf_content)) as pdf:
    for page_num, page in enumerate(pdf.pages):
        text = page.extract_text()
        if text:
            print(f"\n--- Page {page_num + 1} ---")
            # Print text with line numbers
            lines = text.split('\n')
            for i, line in enumerate(lines[:30], 1):  # First 30 lines
                print(f"{i:3}: {line}")

            # Check for specific patterns
            print("\n--- Pattern Checks ---")

            # Look for card account number
            if "4421" in text:
                import re
                matches = re.findall(r'4421[^a-z]*8624', text, re.IGNORECASE)
                print(f"Card number patterns found: {matches}")

            # Look for statement period
            if "From:" in text or "To:" in text:
                import re
                # Try to find statement period
                period_match = re.search(r'From:([^T\n]+?)To:([^\n]+)', text, re.IGNORECASE)
                if period_match:
                    print(f"Statement period found: From:{period_match.group(1)} To:{period_match.group(2)}")

            # Look for opening balance
            if "OPENING BALANCE" in text.upper():
                import re
                balance_match = re.search(r'OPENING\s+BALANCE\s+([\d.,]+)', text, re.IGNORECASE)
                if balance_match:
                    print(f"Opening balance found: {balance_match.group(1)}")