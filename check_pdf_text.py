import pdfplumber

# Open and extract text from PDF
with pdfplumber.open("Bank_IBAN_Letter_English.pdf") as pdf:
    for i, page in enumerate(pdf.pages):
        text = page.extract_text()
        print(f"=== Page {i+1} ===")
        print(text)
        print("\n" + "="*50 + "\n")

        # Show each line separately
        print("Lines:")
        for j, line in enumerate(text.split('\n')):
            print(f"{j}: '{line}'")