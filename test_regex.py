import re

text = """Date: 11 August 2025
To Whom It May Concern,
This letter is to confirm that the following IBAN belongs to the account holder listed
below:
Bank Name: Gulf International Bank
Account Holder: Mr. John Doe
IBAN: SA03 8000 0000 6080 1016 7519
SWIFT Code: GULFSARIXXX
This account is active and in good standing with our bank.
Sincerely,
Gulf International Bank"""

# Test current patterns
patterns = [
    r'Account\s+Holder\s*:?\s*([^\n,;]+)',
    r'Beneficiary\s*(?:Name)?\s*:?\s*([^\n,;]+)',
    r'Name\s+of\s+Account\s*:?\s*([^\n,;]+)',
    r'Customer\s+Name\s*:?\s*([^\n,;]+)',
    r'Account\s+Owner\s*:?\s*([^\n,;]+)',
    r'Payee\s*(?:Name)?\s*:?\s*([^\n,;]+)',
    r'(?:Mr\.|Mrs\.|Ms\.|Dr\.)\s+[A-Za-z\s]+(?=\n|$)'
]

print("Testing patterns for account_holder:")
for i, pattern in enumerate(patterns):
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if match:
        print(f"Pattern {i}: Found '{match.group(1) if match.lastindex else match.group(0)}'")
    else:
        print(f"Pattern {i}: No match")

print("\n" + "="*50 + "\n")

# Test specific pattern with IGNORECASE
pattern = r'Account\s+Holder\s*:\s*([^\n]+)'
match = re.search(pattern, text, re.IGNORECASE)
if match:
    print(f"Direct match: '{match.group(1)}'")

# Check what's happening with the search
print("\nSearching for 'account holder' in text:")
import re
matches = list(re.finditer(r'account\s+holder.*', text, re.IGNORECASE))
for m in matches:
    print(f"Found at position {m.start()}: '{m.group()}'")