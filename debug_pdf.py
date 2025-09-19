#!/usr/bin/env python
"""
Debug PDF content extraction
"""
import pdfplumber

def debug_pdf():
    with pdfplumber.open("statement.pdf") as pdf:
        print(f"PDF has {len(pdf.pages)} pages")

        for page_num, page in enumerate(pdf.pages):
            print(f"\n{'='*60}")
            print(f"Page {page_num + 1}")
            print(f"{'='*60}")

            # Extract text
            text = page.extract_text()
            if text:
                print("\n📝 Text content (first 500 chars):")
                print(text[:500])

            # Extract tables
            tables = page.extract_tables()
            print(f"\n📊 Found {len(tables)} tables")

            for table_num, table in enumerate(tables):
                print(f"\nTable {table_num + 1}: {len(table)} rows x {len(table[0]) if table else 0} columns")
                if table:
                    # Print first few rows
                    for row_idx, row in enumerate(table[:5]):
                        print(f"  Row {row_idx}: {row}")
                    if len(table) > 5:
                        print(f"  ... and {len(table) - 5} more rows")

if __name__ == "__main__":
    debug_pdf()