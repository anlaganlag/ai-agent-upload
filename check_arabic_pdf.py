import pdfplumber

# Check what text is extracted from the Arabic PDF
with pdfplumber.open("Bank_IBAN_Letter_Arabic.pdf") as pdf:
    print("Number of pages:", len(pdf.pages))
    for i, page in enumerate(pdf.pages):
        text = page.extract_text()
        print(f"\n=== Page {i+1} ===")
        if text:
            print("Text found:")
            print(text)
            print(f"\nText length: {len(text)}")

            # Check for Arabic characters
            arabic_chars = 'ابتثجحخدذرزسشصضطظعغفقكلمنهويءآأؤإئةى'
            has_arabic = any(char in text for char in arabic_chars)
            print(f"Contains Arabic: {has_arabic}")

            # Show first 500 chars
            print(f"\nFirst 500 chars: {text[:500]}")
        else:
            print("No text extracted (might be image-based PDF)")