"""
Text extraction adapter for PDF, Excel, and CSV files
"""
import re
import csv
import io
from typing import Dict, Any, List, Optional
import logging

import pdfplumber
import pandas as pd

from .base import BaseAdapter, ExtractionResult


class TextAdapter(BaseAdapter):
    """Adapter for extracting text from various document formats"""

    def __init__(self):
        super().__init__()
        self.supported_extensions = ['.pdf', '.xlsx', '.xls', '.csv']

    async def extract(
        self,
        content: bytes,
        fields: List[str],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, ExtractionResult]:
        """Extract fields using text-based methods"""
        options = options or {}
        file_type = options.get('file_type', 'pdf')

        # Extract text based on file type
        try:
            if file_type == 'pdf':
                text = self._extract_pdf_text(content)
            elif file_type in ['xlsx', 'xls']:
                text = self._extract_excel_text(content, file_type)
            elif file_type == 'csv':
                text = self._extract_csv_text(content)
            else:
                text = ""
                self.logger.warning(f"Unsupported file type for text extraction: {file_type}")
        except Exception as e:
            self.logger.error(f"Failed to extract text: {str(e)}")
            text = ""

        # Extract fields from text
        results = {}
        for field in fields:
            value = self._extract_field_from_text(text, field, options)
            results[field] = self.format_result(
                field_name=field,
                value=value,
                method='pattern_match' if value else 'text_extraction',
                error=None if value else f"Field '{field}' not found in text"
            )

        return results

    def can_handle(self, file_type: str, content: bytes) -> bool:
        """Check if this adapter can handle the file type"""
        return any(file_type.endswith(ext) for ext in self.supported_extensions)

    def _extract_pdf_text(self, content: bytes) -> str:
        """Extract text from PDF using pdfplumber"""
        text = ""
        try:
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            self.logger.error(f"PDF extraction error: {str(e)}")
        return text

    def _extract_excel_text(self, content: bytes, file_type: str) -> str:
        """Extract text from Excel files using pandas"""
        text = ""
        try:
            # Read Excel file
            excel_file = pd.ExcelFile(io.BytesIO(content))

            # Process all sheets
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(excel_file, sheet_name=sheet_name)
                # Convert dataframe to string representation
                sheet_text = f"Sheet: {sheet_name}\n"
                sheet_text += df.to_string(index=False)
                text += sheet_text + "\n\n"
        except Exception as e:
            self.logger.error(f"Excel extraction error: {str(e)}")
        return text

    def _extract_csv_text(self, content: bytes) -> str:
        """Extract text from CSV files"""
        text = ""
        try:
            # Decode bytes to string
            csv_string = content.decode('utf-8', errors='ignore')

            # Parse CSV
            csv_reader = csv.reader(io.StringIO(csv_string))
            rows = list(csv_reader)

            # Convert to text format
            if rows:
                # Use first row as headers if available
                headers = rows[0] if len(rows) > 0 else []
                text = "Headers: " + ", ".join(headers) + "\n"

                # Add data rows
                for i, row in enumerate(rows[1:], 1):
                    text += f"Row {i}: " + ", ".join(row) + "\n"
        except Exception as e:
            self.logger.error(f"CSV extraction error: {str(e)}")
        return text

    def _extract_field_from_text(
        self,
        text: str,
        field_name: str,
        options: Dict[str, Any]
    ) -> Optional[Any]:
        """Extract a specific field from text using patterns and heuristics"""
        if not text:
            return None

        # Common field patterns
        field_patterns = {
            'invoice_number': [
                r'Invoice\s*#?\s*:?\s*([A-Z0-9\-]+)',
                r'Invoice\s+Number\s*:?\s*([A-Z0-9\-]+)',
                r'Bill\s*#?\s*:?\s*([A-Z0-9\-]+)'
            ],
            'total_amount': [
                r'Total\s*:?\s*\$?\s*([\d,]+\.?\d*)',
                r'Amount\s+Due\s*:?\s*\$?\s*([\d,]+\.?\d*)',
                r'Grand\s+Total\s*:?\s*\$?\s*([\d,]+\.?\d*)'
            ],
            'date': [
                r'Date\s*:?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
                r'Invoice\s+Date\s*:?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
                r'(\d{4}-\d{2}-\d{2})'  # ISO format
            ],
            'email': [
                r'\b([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})\b'
            ],
            'phone': [
                r'(?:Phone|Tel|Mobile)\s*:?\s*([\d\-\+\(\)\s]+)',
                r'\b(\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9})\b'
            ],
            'iban': [
                r'IBAN\s*:?\s*([A-Z]{2}\d{2}[\s\d]+)',
                r'Account\s+Number\s*:?\s*([A-Z]{2}\d{2}[\s\d]+)',
                r'\b([A-Z]{2}\d{2}[\s\d]+)\b(?=\s|$)',
                r'International\s+Bank\s+Account\s+Number\s*:?\s*([A-Z]{2}\d{2}[\s\d]+)'
            ],
            'swift_code': [
                r'SWIFT\s*(?:Code)?\s*:?\s*([A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?)',
                r'BIC\s*(?:Code)?\s*:?\s*([A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?)',
                r'SWIFT/BIC\s*:?\s*([A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?)',
                r'Bank\s+Identifier\s+Code\s*:?\s*([A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?)',
                r'\b([A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?)\b(?=.*(?:SWIFT|BIC))'
            ],
            'bank_name': [
                r'Bank\s*(?:Name)?\s*:?\s*([^\n,;]+)',
                r'Financial\s+Institution\s*:?\s*([^\n,;]+)',
                r'Beneficiary\s+Bank\s*:?\s*([^\n,;]+)',
                r'(?:at|with)\s+([A-Za-z\s]+Bank[A-Za-z\s]*)',
                r'([A-Za-z\s]+Bank[A-Za-z\s]*)\s*(?:Limited|Ltd|Inc|Corp)?'
            ],
            'account_holder': [
                r'Account\s+Holder\s*:\s*([^\n,;]+)',  # With colon (higher priority)
                r'Beneficiary\s*(?:Name)?\s*:\s*([^\n,;]+)',  # With colon
                r'Customer\s+Name\s*:\s*([^\n,;]+)',  # With colon
                r'Account\s+Owner\s*:\s*([^\n,;]+)',  # With colon
                r'Name\s+of\s+Account\s*:\s*([^\n,;]+)',  # With colon
                r'Payee\s*(?:Name)?\s*:\s*([^\n,;]+)',  # With colon
                r'(?:Mr\.|Mrs\.|Ms\.|Dr\.)\s+[A-Za-z\s]+(?=\n|$)'  # Match names with titles
            ],
            'bank_address': [
                r'Bank\s+Address\s*:?\s*([^\n]+)',
                r'Branch\s+Address\s*:?\s*([^\n]+)',
                r'Address\s*:?\s*([^\n]+)(?=.*Bank)',
                r'Location\s*:?\s*([^\n]+)'
            ],
            # Enhanced bank statement patterns
            'card_account_number': [
                r'(?:Card\s+Account\s+Number|Card\s+Number|Account\s+Number)\s*:?\s*(\d{4}\s*(?:XX+|X{4})\s*(?:XX+|X{4})\s*\d{4})',
                r'(?:卡账号|卡号)\s*:?\s*(\d{4}\s*(?:XX+|X{4})\s*(?:XX+|X{4})\s*\d{4})',
                r'(\d{4}\s*(?:XX+|X{4})\s*(?:XX+|X{4})\s*\d{4})'  # Standalone masked card number pattern
            ],
            'statement_period': [
                r'(?:Statement\s+Period|Period|对账期间)\s*:?\s*From\s*:?\s*([^T]+?)\s+To\s*:?\s*([^\n]+)',
                r'From\s*:?\s*([^T]+?)\s+To\s*:?\s*([^\n]+)',
                r'(?:对账期间|账单周期)\s*:?\s*([^到]+?)(?:到|至)\s*([^\n]+)',
                r'(\d{1,2}(?:st|nd|rd|th)?\s+\w{3}\s+\d{4})\s*(?:to|To)\s*(\d{1,2}(?:st|nd|rd|th)?\s+\w{3}\s+\d{4})'
            ],
            'opening_balance': [
                r'(?:OPENING\s+BALANCE|Opening\s+Balance|期初余额)\s*:?\s*([\d,]+\.?\d*)',
                r'(?:Previous\s+Balance|Balance\s+Forward)\s*:?\s*([\d,]+\.?\d*)',
                r'(?:Balance\s+Brought\s+Forward)\s*:?\s*([\d,]+\.?\d*)'
            ],
            'closing_balance': [
                r'(?:CLOSING\s+BALANCE|Closing\s+Balance|期末余额)\s*:?\s*([\d,]+\.?\d*)',
                r'(?:Total\s+Payment\s+Due|Amount\s+Due|New\s+Balance)\s*:?\s*([\d,]+\.?\d*)',
                r'(?:Current\s+Balance|Statement\s+Balance)\s*:?\s*([\d,]+\.?\d*)',
                r'(?:Total\s+Outstanding|Outstanding\s+Balance)\s*:?\s*([\d,]+\.?\d*)'
            ],
            'minimum_payment': [
                r'(?:Minimum\s+Payment|Min\s+Payment|最低还款额)\s*:?\s*([\d,]+\.?\d*)',
                r'(?:Minimum\s+Amount\s+Due)\s*:?\s*([\d,]+\.?\d*)'
            ],
            'due_date': [
                r'(?:Due\s+Date|Payment\s+Due\s+Date|到期日)\s*:?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
                r'(?:Payment\s+Due\s+By)\s*:?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
                r'(?:Due\s+Date|到期日)\s*:?\s*(\d{1,2}(?:st|nd|rd|th)?\s+\w{3}\s+\d{4})'
            ]
        }

        # Try specific patterns for known field types
        patterns = field_patterns.get(field_name.lower(), [])

        # Add generic pattern based on field name
        patterns.append(rf'{field_name}\s*:?\s*([^\n]+)')

        # Try each pattern
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                # Special handling for statement_period which has two capture groups
                if field_name.lower() == 'statement_period' and len(match.groups()) >= 2:
                    from_date = match.group(1).strip()
                    to_date = match.group(2).strip()
                    value = f"From: {from_date} To: {to_date}"
                else:
                    value = match.group(1).strip()

                # Clean up the value
                value = self._clean_extracted_value(value, field_name)
                if value:
                    return value

        # Fallback: Look for field name and get the next word/value
        field_index = text.lower().find(field_name.lower())
        if field_index != -1:
            # Get text after field name
            after_field = text[field_index + len(field_name):].strip()
            # Skip common separators
            after_field = re.sub(r'^[:\-=]\s*', '', after_field)
            # Get the first meaningful value
            match = re.match(r'([^\n,;]+)', after_field)
            if match:
                return self._clean_extracted_value(match.group(1), field_name)

        return None

    def _clean_extracted_value(self, value: str, field_name: str) -> Optional[str]:
        """Clean and validate extracted value"""
        if not value:
            return None

        # Remove extra whitespace
        value = ' '.join(value.split())

        # Field-specific cleaning
        if 'amount' in field_name.lower() or 'price' in field_name.lower():
            # Remove currency symbols and convert to number
            value = re.sub(r'[^\d.,]', '', value)
            value = value.replace(',', '')
            try:
                return float(value)
            except:
                return value

        elif 'date' in field_name.lower():
            # Standardize date format (basic)
            value = value.strip()
            # Remove trailing punctuation
            value = re.sub(r'[.,;:]+$', '', value)

        elif 'email' in field_name.lower():
            # Validate email format
            if '@' not in value:
                return None
            value = value.lower()

        elif 'iban' in field_name.lower():
            # Clean IBAN - remove spaces and validate format
            value = value.replace(' ', '').upper()
            # Basic IBAN validation (2 letters + 2 digits + up to 30 alphanumeric)
            if not re.match(r'^[A-Z]{2}\d{2}[A-Z0-9]{1,30}$', value):
                return None
            # Format IBAN with spaces every 4 characters for readability
            formatted = ' '.join([value[i:i+4] for i in range(0, len(value), 4)])
            return formatted

        elif 'swift' in field_name.lower() or 'bic' in field_name.lower():
            # Clean SWIFT/BIC code - remove spaces and validate format
            value = value.replace(' ', '').upper()
            # SWIFT code validation (6 letters + 2 alphanumeric + optional 3 alphanumeric)
            if not re.match(r'^[A-Z]{6}[A-Z0-9]{2}([A-Z0-9]{3})?$', value):
                return None

        elif 'bank_name' in field_name.lower():
            # Clean bank name
            value = value.strip()
            # Remove common suffixes if they appear alone
            value = re.sub(r'\s*\(.*?\)\s*$', '', value)  # Remove parenthetical info
            value = re.sub(r'[.,;:]+$', '', value)  # Remove trailing punctuation

        elif 'account_holder' in field_name.lower():
            # Clean account holder name
            value = value.strip()
            value = re.sub(r'[.,;:]+$', '', value)  # Remove trailing punctuation
            # Keep titles like Mr., Mrs., etc. as they are part of the formal name

        elif 'card_account_number' in field_name.lower():
            # Clean card account number - preserve masked format
            value = re.sub(r'\s+', ' ', value)  # Normalize spaces
            value = value.strip()

        elif 'statement_period' in field_name.lower():
            # Clean statement period
            value = value.strip()
            # Remove trailing punctuation
            value = re.sub(r'[.,;:]+$', '', value)

        elif 'balance' in field_name.lower() or 'payment' in field_name.lower():
            # Clean balance and payment amounts
            value = re.sub(r'[^\d.,\-]', '', value)
            value = value.replace(',', '')
            try:
                return float(value) if value else None
            except:
                return value

        elif 'due_date' in field_name.lower():
            # Clean due date
            value = value.strip()
            value = re.sub(r'[.,;:]+$', '', value)

        # Remove quotes if present
        value = value.strip('"\'')

        return value if value else None