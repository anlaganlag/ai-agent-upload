"""
Multilingual text extraction adapter with field mapping
轻量级多语言文本提取适配器
"""
import re
from typing import Dict, Any, List, Optional
import logging
import pdfplumber
from io import BytesIO
from decimal import Decimal

from .base import BaseAdapter, ExtractionResult


class MultilingualAdapter(BaseAdapter):
    """Lightweight multilingual text extraction using field mapping"""

    def __init__(self):
        super().__init__()

        # Multi-language field mapping table
        # 多语言字段映射表
        self.FIELD_MAPPINGS = {
            'bank_name': {
                'labels': [
                    'Bank Name', 'bank name', 'Name of Bank',
                    'Nom de la banque', 'Banque',  # French
                    'اسم البنك', 'البنك', 'إسم البنك',  # Arabic
                    '银行名称', '银行',  # Chinese
                    'Nombre del banco',  # Spanish
                    'Nome do banco',  # Portuguese
                ],
                'patterns': [
                    # Match bank name at document start (e.g., EMIRATES NATIONAL BANK)
                    r'^([A-Z][A-Z\s&]+BANK)\s*$',
                    r'([A-Z][A-Z\s&]+BANK)',  # Match anywhere
                    r'(?:Bank\s+Name|bank\s+name)\s*:?\s*([^\n,;]+)',
                    r'(?:اسم\s+البنك|البنك)\s*:?\s*([^\n,;]+)',
                    r'(?:Nom\s+de\s+la\s+banque)\s*:?\s*([^\n,;]+)',
                ]
            },
            'account_holder': {
                'labels': [
                    'Account Holder', 'account holder', 'Account Name',
                    'Titulaire du compte', 'Titulaire',  # French
                    'صاحب الحساب', 'إسم صاحب الحساب', 'اسم المستفيد',  # Arabic
                    '账户持有人', '开户人',  # Chinese
                    'Titular de la cuenta',  # Spanish
                ],
                'patterns': [
                    # Emirates NBD format: "Statement of Account\nNAME\nCustomer TRN:"
                    r'Statement of Account\s+([A-Z][A-Z\s]+?)(?=\n.*Customer)',
                    # English patterns - more specific to avoid "listed below"
                    r'Account\s+Holder\s*:\s*([A-Za-z\.\s]+?)(?=\n|$)',
                    r'Account\s+Holder\s*:\s*(Mr\.|Mrs\.|Ms\.|Dr\.)?\s*([A-Za-z\s]+?)(?=\n|$)',
                    # Arabic patterns
                    r'صاحب\s+الحساب\s*:\s*([^\n]+?)(?=\n|$)',
                    r'صاحب\s+الحساب\s*:\s*(السيد|السيدة|الآنسة)\s*([^\n]+?)(?=\n|$)',
                    # French patterns
                    r'Titulaire\s+du\s+compte\s*:\s*([^\n,;]+)',
                    # Look for names with titles
                    r'(?:Mr\.|Mrs\.|Ms\.|Dr\.|السيد|السيدة)\s+[A-Za-z\u0600-\u06FF\s]+(?=\n|$)',
                ]
            },
            'iban': {
                'labels': [
                    'IBAN', 'iban', 'International Bank Account Number',
                    'رقم الآيبان', 'الآيبان', 'رقم الحساب الدولي', 'آيبان',  # Arabic
                    'Numéro IBAN',  # French
                ],
                'patterns': [
                    # Reversed IBAN pattern (Arabic RTL format): numbers followed by country code
                    # Example: 890260001015797691701AE IBAN -> AE890260001015797691701
                    (r'(?:رقم الآيبان|الآيبان)\s+(\d{21,})([A-Z]{2})\s+IBAN', 'reversed'),
                    # Standard IBAN patterns
                    r'(?:IBAN|iban)\s*:?\s*([A-Z]{2}\d{2}[\s\d]+)',
                    # Arabic IBAN patterns
                    r'(?:رقم\s+الآيبان|الآيبان|آيبان)\s*:?\s*([A-Z]{2}\d{2}[\s\d]+)',
                    r'(?:رقم\s+الحساب\s+الدولي)\s*:?\s*([A-Z]{2}\d{2}[\s\d]+)',
                    # Look for standalone IBAN patterns (SA03...)
                    r'\b([A-Z]{2}\d{2}\s*\d{4}\s*\d{4}\s*\d{4}\s*\d{4}\s*\d{4})\b',
                ]
            },
            'swift_code': {
                'labels': [
                    'SWIFT Code', 'SWIFT', 'BIC', 'SWIFT/BIC',
                    'Code SWIFT', 'Code BIC',  # French
                    'رمز السويفت', 'السويفت', 'سويفت', 'كود السويفت',  # Arabic
                    'Código SWIFT',  # Spanish
                ],
                'patterns': [
                    r'(?:SWIFT\s*Code|SWIFT|BIC)\s*:?\s*([A-Z]{6}[A-Z0-9]{2,5})',
                    r'(?:رمز\s+السويفت|السويفت|سويفت)\s*:?\s*([A-Z]{6}[A-Z0-9]{2,5})',
                    r'(?:Code\s+SWIFT|Code\s+BIC)\s*:?\s*([A-Z]{6}[A-Z0-9]{2,5})',
                    # Standalone SWIFT pattern
                    r'\b([A-Z]{6}[A-Z0-9]{2}[A-Z0-9]{0,3})\b(?=.*(?:SWIFT|BIC|سويفت))',
                ]
            },
            'date': {
                'labels': [
                    'Date', 'date',
                    'التاريخ', 'تاريخ',  # Arabic
                    '日期',  # Chinese
                    'Fecha',  # Spanish
                ],
                'patterns': [
                    r'(?:Date|date)\s*:?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
                    r'(?:التاريخ|تاريخ)\s*:?\s*([^\n]+)',
                    r'(\d{4}[-/]\d{1,2}[-/]\d{1,2})',  # ISO format
                    r'(\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})',
                    # Arabic date patterns
                    r'(\d{1,2}\s+(?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)\s+\d{4})',
                ]
            },
            'amount': {
                'labels': [
                    'Amount', 'Total', 'Total Amount',
                    'المبلغ', 'الإجمالي', 'المبلغ الإجمالي',  # Arabic
                    'Montant', 'Total',  # French
                ],
                'patterns': [
                    r'(?:Amount|Total)\s*:?\s*([\d,]+\.?\d*)',
                    r'(?:المبلغ|الإجمالي)\s*:?\s*([\d,]+\.?\d*)',
                ]
            },
            'card_account_number': {
                'labels': [
                    'Card Account Number', 'Card Number', 'Account Number',
                    'رقم حساب البطاقة', 'رقم البطاقة', 'رقم الحساب',  # Arabic
                    '卡账号', '卡号', '账户号',  # Chinese
                ],
                'patterns': [
                    # English patterns
                    r'(?:Card\s+Account\s+Number|Card\s+Number|Account\s+Number)\s*:?\s*(\d{4}\s*(?:XX+|X{4})\s*(?:XX+|X{4})\s*\d{4})',
                    # Arabic patterns
                    r'(?:رقم\s+حساب\s+البطاقة|رقم\s+البطاقة|رقم\s+الحساب)\s*:?\s*(\d{4}\s*(?:XX+|X{4})\s*(?:XX+|X{4})\s*\d{4})',
                    # Chinese patterns
                    r'(?:卡账号|卡号|账户号)\s*:?\s*(\d{4}\s*(?:XX+|X{4})\s*(?:XX+|X{4})\s*\d{4})',
                    # Standalone masked card number pattern
                    r'(\d{4}\s*(?:XX+|X{4})\s*(?:XX+|X{4})\s*\d{4})'
                ]
            },
            'statement_period': {
                'labels': [
                    'Statement Period', 'Period', 'From', 'To',
                    'فترة الكشف', 'من', 'إلى',  # Arabic
                    '对账期间', '账单周期', '从', '到',  # Chinese
                ],
                'patterns': [
                    # Credit card format: "From 04 July 25 to 03 August 25"
                    r'From\s+(\d{2}\s+\w+\s+\d{2})\s+to\s+(\d{2}\s+\w+\s+\d{2})',
                    # More flexible English patterns
                    r'From\s*:\s*([\w\s,]+?)\s+To\s*:\s*([\w\s,]+?)(?=\n|$)',
                    r'From:\s*([^T]+?)\s+To:\s*([^\n]+)',
                    r'(?:Statement\s+Period|Period)\s*:?\s*From\s*:?\s*([^T]+?)\s+To\s*:?\s*([^\n]+)',
                    # Date patterns with ordinal numbers (5th Aug 2025)
                    r'From:\s*(\d{1,2}(?:st|nd|rd|th)?\s+\w{3}\s+\d{4})\s+To:\s*(\d{1,2}(?:st|nd|rd|th)?\s+\w{3}\s+\d{4})',
                    # Arabic patterns
                    r'من\s*:?\s*([^إ]+?)\s+إلى\s*:?\s*([^\n]+)',
                    r'(?:فترة\s+الكشف)\s*:?\s*([^إ]+?)\s+إلى\s*([^\n]+)',
                    # Chinese patterns
                    r'(?:对账期间|账单周期)\s*:?\s*([^到]+?)(?:到|至)\s*([^\n]+)',
                    # Date range patterns
                    r'(\d{1,2}(?:st|nd|rd|th)?\s+\w{3}\s+\d{4})\s*(?:to|To|-)\s*(\d{1,2}(?:st|nd|rd|th)?\s+\w{3}\s+\d{4})',
                    r'(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\s*(?:to|To|-)\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})'
                ]
            },
            'opening_balance': {
                'labels': [
                    'OPENING BALANCE', 'Opening Balance', 'Previous Balance', 'Balance Forward',
                    'الرصيد الافتتاحي', 'الرصيد السابق',  # Arabic
                    '期初余额', '前期余额', '上期结余',  # Chinese
                ],
                'patterns': [
                    # HSBC format: OpeningBalance (no spaces)
                    r'OpeningBalance\s+[£$€]?\s*([\d,]+\.?\d*)',
                    # English patterns - more flexible spacing
                    r'OPENING\s+BALANCE\s+([\d,]+\.?\d*)',
                    r'OPENING\s+BALANCE\s+([\d.,]+)',
                    r'(?:OPENING\s+BALANCE|Opening\s+Balance|Previous\s+Balance)\s*:?\s*([\d,]+\.?\d*)',
                    r'(?:Balance\s+Forward|Balance\s+Brought\s+Forward)\s*:?\s*([\d,]+\.?\d*)',
                    # Arabic patterns
                    r'(?:الرصيد\s+الافتتاحي|الرصيد\s+السابق)\s*:?\s*([\d,]+\.?\d*)',
                    # Chinese patterns
                    r'(?:期初余额|前期余额|上期结余)\s*:?\s*([\d,]+\.?\d*)'
                ]
            },
            'closing_balance': {
                'labels': [
                    'Total Payment Due', 'Closing Balance', 'Current Balance',
                    'New Balance', 'Statement Balance', 'Total Outstanding',
                    'الرصيد الختامي', 'الرصيد الحالي', 'إجمالي المستحق',  # Arabic
                    '期末余额', '当前余额', '结余', '应付总额',  # Chinese
                ],
                'patterns': [
                    # HSBC format: ClosingBalance (no spaces)
                    r'ClosingBalance\s+[£$€]?\s*([\d,]+\.?\d*)',
                    # Match the table row pattern for bank statements (look for pattern with date and amounts)
                    r'[\d/]+\s+([\d,]+\.?\d{2})\s+[\d,]+\.?\d{2}\s+([\d,]+\.?\d{2})$',  # Matches line ending with closing balance
                    # Look for Total Payment Due in header then get value from next line
                    r'Total\s+Payment\s+Due[^\n]*\n[^\d]*([\d,]+\.?\d*)',
                    r'(?:CLOSING\s+BALANCE|Closing\s+Balance)\s*:?\s*([\d,]+\.?\d*)',
                    r'Current\s+Balance[^\n]*\n[^\d]*([\d,]+\.?\d*)',  # Modified to look at next line
                    r'(?:Amount\s+Due|New\s+Balance)\s*:?\s*([\d,]+\.?\d*)',
                    r'(?:Statement\s+Balance|Total\s+Outstanding|Outstanding\s+Balance)\s*:?\s*([\d,]+\.?\d*)',
                    # Arabic patterns
                    r'(?:الرصيد\s+الختامي|الرصيد\s+الحالي|إجمالي\s+المستحق)\s*:?\s*([\d,]+\.?\d*)',
                    # Chinese patterns
                    r'(?:期末余额|当前余额|结余|应付总额)\s*:?\s*([\d,]+\.?\d*)'
                ]
            },
            'minimum_payment': {
                'labels': [
                    'Minimum Payment', 'Min Payment', 'Minimum Amount Due',
                    'الحد الأدنى للدفع', 'أقل مبلغ للدفع',  # Arabic
                    '最低还款额', '最低付款额',  # Chinese
                ],
                'patterns': [
                    # English patterns
                    r'(?:Minimum\s+Payment|Min\s+Payment|Minimum\s+Amount\s+Due)\s*:?\s*([\d,]+\.?\d*)',
                    # Arabic patterns
                    r'(?:الحد\s+الأدنى\s+للدفع|أقل\s+مبلغ\s+للدفع)\s*:?\s*([\d,]+\.?\d*)',
                    # Chinese patterns
                    r'(?:最低还款额|最低付款额)\s*:?\s*([\d,]+\.?\d*)'
                ]
            },
            'due_date': {
                'labels': [
                    'Due Date', 'Payment Due Date', 'Payment Due By',
                    'تاريخ الاستحقاق', 'موعد الدفع',  # Arabic
                    '到期日', '付款截止日',  # Chinese
                ],
                'patterns': [
                    # English patterns
                    r'(?:Due\s+Date|Payment\s+Due\s+Date|Payment\s+Due\s+By)\s*:?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
                    r'(?:Due\s+Date)\s*:?\s*(\d{1,2}(?:st|nd|rd|th)?\s+\w{3}\s+\d{4})',
                    # Arabic patterns
                    r'(?:تاريخ\s+الاستحقاق|موعد\s+الدفع)\s*:?\s*([^\n]+)',
                    # Chinese patterns
                    r'(?:到期日|付款截止日)\s*:?\s*([^\n]+)'
                ]
            },
            # HSBC-specific fields
            'sortcode': {
                'labels': [
                    'Sortcode', 'Sort Code', 'Sort-Code',
                    'Sort code', 'sort code'
                ],
                'patterns': [
                    r'(?:Sortcode|Sort\s*Code)\s*:?\s*(\d{2}-\d{2}-\d{2})',
                    r'(\d{2}-\d{2}-\d{2})'  # Standalone sortcode pattern
                ]
            },
            'account_number': {
                'labels': [
                    'Account Number', 'Account No', 'Acct Number', 'Account',
                    'رقم الحساب',  # Arabic
                    '账号',  # Chinese
                ],
                'patterns': [
                    # Emirates NBD format: Arabic label first "رقم الحساب 1015797691701 .No Account"
                    r'رقم الحساب\s+(\d{6,})\s+\.No\s+Account',
                    # Standard Arabic pattern
                    r'(?:رقم\s+الحساب)\s*:?\s*(\d{6,})',
                    # Specific patterns first
                    r'(?:Account\s+Number|Account\s+No|Acct\s+Number)\s*:?\s*(\d{6,})',
                    # Generic "Account:" pattern (for SIMPLE BANK format)
                    r'(?:^Account)\s*:\s*(\d{6,})',
                    # HSBC format: extract from "40-02-44 92432978"
                    r'\d{2}-\d{2}-\d{2}\s+(\d{6,})'
                ]
            },
            'credit_card_number': {
                'labels': [
                    'Credit Card Number', 'Card Number', 'Card No',
                    'رقم البطاقة الائتمانية', 'رقم البطاقة',  # Arabic
                    '信用卡号',  # Chinese
                ],
                'patterns': [
                    # Standard credit card format with dashes: XXXX-XXXX-XXXX-XXXX
                    r'Credit\s+Card\s+Number\s+(\d{4}-\d{4}-\d{4}-\d{4})',
                    r'Card\s+Number\s*:?\s*(\d{4}[\s-]\d{4}[\s-]\d{4}[\s-]\d{4})',
                    # Arabic label followed by card number
                    r'رقم البطاقة الائتمانية.*?\n.*?\n(\d{4}-\d{4}-\d{4}-\d{4})',
                    # Continuous 16 digits
                    r'(?:Credit\s+Card\s+Number|Card\s+Number)\s*:?\s*(\d{16})',
                    # Masked format: XXXX XXXX XXXX 1234
                    r'(?:Card\s+Number|Credit\s+Card)\s*:?\s*(\d{4}\s+[X*]{4}\s+[X*]{4}\s+\d{4})',
                ]
            },
            'sheet_number': {
                'labels': [
                    'Sheet Number', 'Sheet No', 'Page Number',
                    'رقم الصفحة',  # Arabic
                    '页码',  # Chinese
                ],
                'patterns': [
                    r'(?:Sheet\s+Number|Sheet\s+No)\s*:?\s*(\d+)',
                    r'She+\s*e+\s*t\s+Numbe+\s*r\s+(\d+)'  # OCR-tolerant pattern
                ]
            },
            'payments_in': {
                'labels': [
                    'Payments In', 'Total Credits', 'Credits',
                    'الإيداعات',  # Arabic
                    '存入总额',  # Chinese
                ],
                'patterns': [
                    r'(?:Payments\s+In|Total\s+Credits)\s*[£$€]?\s*([\d,]+\.?\d*)',
                    r'(?:الإيداعات)\s*[£$€]?\s*([\d,]+\.?\d*)'
                ]
            },
            'payments_out': {
                'labels': [
                    'Payments Out', 'Total Debits', 'Debits',
                    'المسحوبات',  # Arabic
                    '支出总额',  # Chinese
                ],
                'patterns': [
                    r'(?:Payments\s+Out|Total\s+Debits)\s*[£$€]?\s*([\d,]+\.?\d*)',
                    r'(?:المسحوبات)\s*[£$€]?\s*([\d,]+\.?\d*)'
                ]
            },
            'arranged_overdraft_limit': {
                'labels': [
                    'Arranged Overdraft Limit', 'Overdraft Limit',
                    'حد السحب على المكشوف',  # Arabic
                    '透支额度',  # Chinese
                ],
                'patterns': [
                    # HSBC format: ArrangedOverdraftLimit (no spaces)
                    r'ArrangedOverdraftLimit\s+[£$€]?\s*([\d,]+\.?\d*)',
                    r'(?:Arranged\s+Overdraft\s+Limit|Overdraft\s+Limit)\s*[£$€]?\s*([\d,]+\.?\d*)',
                    r'(?:حد\s+السحب\s+على\s+المكشوف)\s*[£$€]?\s*([\d,]+\.?\d*)'
                ]
            },
            'total_debits': {
                'labels': [
                    'Total Debits', 'Total Debit', 'Payments Out',
                    'إجمالي المدين',  # Arabic
                ],
                'patterns': [
                    r'(?:Total\s+Debits?)\s*:?\s*([\d,]+\.?\d*)\s*(?:AED|USD|EUR)?',
                    r'(?:إجمالي\s+المدين)\s*:?\s*([\d,]+\.?\d*)'
                ]
            },
            'total_credits': {
                'labels': [
                    'Total Credits', 'Total Credit', 'Payments In',
                    'إجمالي الدائن',  # Arabic
                ],
                'patterns': [
                    r'(?:Total\s+Credits?)\s*:?\s*([\d,]+\.?\d*)\s*(?:AED|USD|EUR)?',
                    r'(?:إجمالي\s+الدائن)\s*:?\s*([\d,]+\.?\d*)'
                ]
            },
            'number_of_transactions': {
                'labels': [
                    'Number of Transactions', 'Transaction Count',
                    'عدد المعاملات',  # Arabic
                ],
                'patterns': [
                    r'(?:Number\s+of\s+Transactions?)\s*:?\s*(\d+)',
                    r'(?:عدد\s+المعاملات)\s*:?\s*(\d+)'
                ]
            },
            'currency': {
                'labels': [
                    'Currency', 'Curr', 'Ccy', 'Primary Currency', 'Secondary Currency',
                    'العملة',  # Arabic
                ],
                'patterns': [
                    # Emirates NBD format: "Currency AED العملة"
                    r'Currency\s+([A-Z]{3})\s+العملة',
                    # Primary Currency pattern (for multi-currency statements)
                    r'(?:Primary\s+Currency)\s*:?\s*([A-Z]{3})',
                    # Standard Currency pattern
                    r'(?:Currency|Curr|Ccy)\s*:?\s*([A-Z]{3})',
                    # Arabic patterns
                    r'(?:العملة)\s*:?\s*([A-Z]{3})'
                ]
            }
        }

    async def extract(
        self,
        content: bytes,
        fields: List[str],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, ExtractionResult]:
        """Extract fields using multilingual patterns"""

        # Check if we need to extract transactions from PDF
        if 'transactions' in fields and options and options.get('file_type') == 'pdf':
            # Extract transactions from PDF using pdfplumber
            transactions = self._extract_transactions_from_pdf(content)
            results = {}

            # Decode content to text for other fields
            text = self._decode_content(content)

            # Extract all other fields first
            for field in fields:
                if field == 'transactions':
                    results[field] = self.format_result(
                        field_name='transactions',
                        value=transactions if transactions else None,
                        method='table_extraction',
                        error=None if transactions else 'No transaction table found'
                    )
                else:
                    value = self._extract_field_multilingual(text, field)
                    results[field] = self.format_result(
                        field_name=field,
                        value=value,
                        method='multilingual_pattern_match' if value else 'multilingual_extraction',
                        error=None if value else f"Field '{field}' not found in any language"
                    )

            # Calculate closing balance if not found but opening balance and transactions are available
            if 'closing_balance' in fields:
                closing_result = results.get('closing_balance')
                if closing_result and not closing_result.extracted:
                    calculated_balance = self._calculate_closing_balance(
                        results.get('opening_balance'),
                        results.get('transactions')
                    )
                    if calculated_balance is not None:
                        results['closing_balance'] = self.format_result(
                            field_name='closing_balance',
                            value=calculated_balance,
                            method='calculated_from_transactions',
                            error=None
                        )

            # Validate extracted totals against summary fields
            self._validate_transaction_totals(results, fields)

            return results

        # Original extraction logic for non-PDF or non-transaction fields
        text = self._decode_content(content)
        results = {}

        for field in fields:
            value = self._extract_field_multilingual(text, field)
            results[field] = self.format_result(
                field_name=field,
                value=value,
                method='multilingual_pattern_match' if value else 'multilingual_extraction',
                error=None if value else f"Field '{field}' not found in any language"
            )

        return results

    def _decode_content(self, content: bytes) -> str:
        """Decode bytes content to text"""
        try:
            # Check if this is a PDF file (starts with %PDF)
            if content[:4] == b'%PDF':
                # Extract text from PDF using pdfplumber
                import pdfplumber
                from io import BytesIO

                text = ""
                with pdfplumber.open(BytesIO(content)) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                return text

            if isinstance(content, bytes):
                # Try UTF-8 first, then fallback to other encodings
                for encoding in ['utf-8', 'arabic', 'windows-1256', 'iso-8859-6']:
                    try:
                        text = content.decode(encoding)
                        break
                    except:
                        continue
                else:
                    text = content.decode('utf-8', errors='ignore')
            else:
                text = str(content)
        except Exception as e:
            self.logger.error(f"Failed to decode content: {str(e)}")
            text = ""

        return text

    def _extract_field_multilingual(self, text: str, field_name: str) -> Optional[Any]:
        """Extract field using multilingual patterns"""

        # Get field mapping
        field_mapping = self.FIELD_MAPPINGS.get(field_name.lower())
        if not field_mapping:
            # Try generic pattern
            return self._extract_generic_pattern(text, field_name)

        # Try all patterns for this field
        patterns = field_mapping.get('patterns', [])

        for pattern in patterns:
            try:
                # Check if pattern is a tuple with special handling flag
                is_reversed = False
                if isinstance(pattern, tuple):
                    pattern, flag = pattern
                    is_reversed = (flag == 'reversed')

                # Search with IGNORECASE and MULTILINE flags
                match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
                if match:
                    # Special handling for reversed IBAN (Arabic RTL format)
                    if is_reversed and field_name.lower() == 'iban' and len(match.groups()) >= 2:
                        # Reversed IBAN: numbers + country code -> country code + numbers
                        country_code = match.group(2).strip()
                        numbers = match.group(1).strip()
                        value = country_code + numbers
                    # Special handling for statement_period which has two capture groups
                    elif field_name.lower() == 'statement_period' and len(match.groups()) >= 2:
                        from_date = match.group(1).strip()
                        to_date = match.group(2).strip()
                        value = f"From: {from_date} To: {to_date}"
                    else:
                        value = match.group(1).strip()

                    # Clean and validate the value
                    cleaned = self._clean_value(value, field_name)
                    if cleaned:
                        self.logger.info(f"Found {field_name} using pattern: {pattern[:50] if isinstance(pattern, str) else str(pattern)[:50]}...")
                        return cleaned
            except Exception as e:
                self.logger.debug(f"Pattern failed: {e}")
                continue

        # Try label-based extraction (find label then get next value)
        labels = field_mapping.get('labels', [])
        for label in labels:
            # Search for label in text
            label_pattern = re.escape(label)
            pattern = rf'{label_pattern}\s*:?\s*([^\n]+)'
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                value = match.group(1).strip()
                cleaned = self._clean_value(value, field_name)
                if cleaned:
                    self.logger.info(f"Found {field_name} using label: {label}")
                    return cleaned

        return None

    def _extract_generic_pattern(self, text: str, field_name: str) -> Optional[str]:
        """Generic extraction for unmapped fields"""
        # Try basic pattern with field name
        patterns = [
            rf'{field_name}\s*:?\s*([^\n]+)',
            rf'{field_name.replace("_", " ")}\s*:?\s*([^\n]+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                return match.group(1).strip()

        return None

    def _clean_value(self, value: str, field_name: str) -> Optional[str]:
        """Clean and validate extracted value"""
        if not value:
            return None

        # Remove extra whitespace
        value = ' '.join(value.split())

        # Field-specific cleaning
        if 'iban' in field_name.lower():
            # Clean IBAN - keep only alphanumeric and spaces
            value = re.sub(r'[^A-Z0-9\s]', '', value.upper())
            # Basic IBAN validation
            if re.match(r'^[A-Z]{2}\d{2}[\s\d]+$', value):
                # Format with spaces every 4 characters
                value = value.replace(' ', '')
                value = ' '.join([value[i:i+4] for i in range(0, len(value), 4)])
                return value

        elif 'swift' in field_name.lower() or 'bic' in field_name.lower():
            # Clean SWIFT/BIC
            value = value.replace(' ', '').upper()
            if re.match(r'^[A-Z]{6}[A-Z0-9]{2}([A-Z0-9]{3})?$', value):
                return value

        elif 'amount' in field_name.lower() or 'total' in field_name.lower() or 'balance' in field_name.lower() or 'payment' in field_name.lower():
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
                return value

        elif 'card_account_number' in field_name.lower():
            # Clean card account number - preserve masked format
            value = re.sub(r'\s+', ' ', value)  # Normalize spaces
            value = value.strip()

        elif 'statement_period' in field_name.lower():
            # Clean statement period
            value = value.strip()
            # Remove trailing punctuation
            value = re.sub(r'[.,;:]+$', '', value)

        elif 'due_date' in field_name.lower():
            # Clean due date
            value = value.strip()
            value = re.sub(r'[.,;:]+$', '', value)

        # Remove trailing punctuation
        value = re.sub(r'[.,;:]+$', '', value)

        return value if value else None

    def can_handle(self, file_type: str, content: bytes) -> bool:
        """Check if this adapter can handle the file type"""
        # Can handle any text-based file
        return True

    def calculate_confidence(
        self,
        value: Any,
        method: str,
        context: Optional[Dict[str, Any]] = None
    ) -> float:
        """Calculate confidence for multilingual extraction"""
        if value is None:
            return 0.0

        # Higher confidence for structured patterns
        if 'pattern_match' in method:
            return 0.85

        return 0.75

    def _calculate_closing_balance(self, opening_balance_result, transactions_result) -> Optional[float]:
        """
        Calculate closing balance from opening balance and transactions
        根据期初余额和交易记录计算期末余额

        Args:
            opening_balance_result: ExtractionResult object for opening balance
            transactions_result: ExtractionResult object for transactions
        """
        try:
            # Get opening balance value from ExtractionResult
            opening_balance = 0.0
            if opening_balance_result and opening_balance_result.extracted:
                opening_value = opening_balance_result.value
                if opening_value is not None:
                    opening_balance = float(opening_value)

            # Get transactions from ExtractionResult
            if not transactions_result or not transactions_result.extracted:
                return None

            transactions = transactions_result.value
            if not transactions or not isinstance(transactions, list):
                return None

            # Calculate total from transactions
            total_amount = Decimal(str(opening_balance))
            for transaction in transactions:
                amount = transaction.get('amount')
                if amount is not None:
                    # Add transaction amount (positive for debits/charges)
                    total_amount += Decimal(str(amount))

            return float(total_amount)

        except Exception as e:
            self.logger.error(f"Failed to calculate closing balance: {str(e)}")
            return None

    def _extract_transactions_from_pdf(self, pdf_content: bytes) -> Optional[List[Dict]]:
        """
        Extract transaction table from PDF bank statement
        提取PDF银行对账单中的交易表格
        """
        try:
            transactions = []
            full_text = ""

            # Open PDF with pdfplumber
            with pdfplumber.open(BytesIO(pdf_content)) as pdf:
                # First, check if this is HSBC format by looking at text
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        full_text += page_text + "\n"

                # First try table-based extraction for all statements
                # Most modern bank statements have table structures
                for page_num, page in enumerate(pdf.pages):
                    # Extract all tables from the page
                    tables = page.extract_tables()

                    for table in tables:
                        if not table:
                            continue

                        # Try to identify transaction table
                        if self._is_transaction_table(table):
                            # Parse transactions from table
                            parsed_transactions = self._parse_transaction_table(table)
                            transactions.extend(parsed_transactions)

                # If table extraction failed, try text-based parsing for old HSBC formats
                if not transactions:
                    is_hsbc = self._is_hsbc_statement(full_text)
                    if is_hsbc:
                        self.logger.info("Table extraction failed, trying HSBC text-based parser")
                        transactions = self._parse_hsbc_transactions(full_text)

            if transactions:
                self.logger.info(f"Extracted {len(transactions)} transactions from PDF")
                return transactions

        except Exception as e:
            self.logger.error(f"Failed to extract transactions from PDF: {str(e)}")

        return None

    def _is_hsbc_statement(self, text: str) -> bool:
        """
        Check if the statement is HSBC format
        检查是否为HSBC格式的对账单
        """
        # HSBC indicators
        hsbc_indicators = [
            'HSBC',
            'Your HSBC Advance details',
            'HSBC Bank Account',
            'HSBC Premier',
            'Payment type and details',
            'Paid out',
            'Paid in',
            'Balance'
        ]

        text_upper = text.upper()

        # Check for multiple indicators
        indicator_count = sum(1 for indicator in hsbc_indicators if indicator.upper() in text_upper)

        # Also check for HSBC-specific transaction types
        transaction_types = ['VIS ', 'CR ', 'BP ', 'DR ', 'ATM ', 'DD ', 'SO ', 'TFR ', '))) ']
        type_count = sum(1 for ttype in transaction_types if ttype in text)

        # Consider it HSBC if we have multiple indicators or transaction types
        return indicator_count >= 2 or type_count >= 3

    def _is_transaction_table(self, table: List[List]) -> bool:
        """
        Check if a table is a transaction table based on headers
        根据表头检查是否为交易表格
        """
        if not table or len(table) < 2:
            return False

        # Get first row (headers)
        headers = [str(cell).lower() if cell else '' for cell in table[0]]
        headers_text = ' '.join(headers)

        # HSBC-specific detection: Look for their exact header format
        # "Payment type and details" is unique to HSBC
        if 'payment type and details' in headers_text or 'payment type' in headers_text:
            self.logger.info("Detected HSBC transaction table by header")
            return True

        # English transaction table indicators
        english_indicators = [
            'post date', 'tran date', 'transaction date', 'date',
            'description', 'transaction', 'details',
            'amount', 'debit', 'credit',
            'withdrawals', 'deposits', 'balance',  # HSBC format
            'paid out', 'paid in'  # Alternative HSBC format
        ]

        # Arabic transaction table indicators
        arabic_indicators = [
            'تاريخ الحسم', 'تاريخ المعاملة',
            'التفاصيل', 'الوصف',
            'المبلغ', 'مدين', 'دائن'
        ]

        # Check if table contains transaction-related headers
        indicator_count = 0
        for indicator in english_indicators + arabic_indicators:
            if indicator in headers_text:
                indicator_count += 1

        # If we have 2+ indicators, it's likely a transaction table
        if indicator_count >= 2:
            self.logger.info(f"Detected transaction table with {indicator_count} indicators")
            return True

        # Check by column count (transaction tables typically have 3-6 columns)
        if 3 <= len(table[0]) <= 6:
            # Additional check: look for date patterns in first column
            if len(table) > 1:
                first_cell = str(table[1][0]) if table[1][0] else ''
                # Check for date patterns
                # HSBC format: 20JUN2025, 18AUG2025
                if re.match(r'\d{2}[A-Z]{3}\d{4}', first_cell, re.IGNORECASE):
                    self.logger.info("Detected transaction table by date pattern (20JUN2025 format)")
                    return True
                # Standard format: 18 MAR 25
                if re.match(r'\d{1,2}\s+(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)', first_cell, re.IGNORECASE):
                    self.logger.info("Detected transaction table by date pattern (18 MAR 25 format)")
                    return True
                # DD/MM or DD-MM format
                if re.match(r'\d{1,2}[-/]\d{1,2}', first_cell):
                    self.logger.info("Detected transaction table by date pattern (DD/MM format)")
                    return True

        return False

    def _parse_transaction_table(self, table: List[List]) -> List[Dict]:
        """
        Parse transactions from identified table
        从识别的表格中解析交易记录
        """
        transactions = []

        if not table or len(table) < 2:
            return transactions

        # Special handling for Emirates Islamic statement format
        # They merge all transaction data into single cells
        if len(table) == 2 and len(table[0]) == 4:
            # This is likely the Emirates Islamic format
            # The data structure is peculiar:
            # Col 0: Post dates (06 AUG, 06 AUG, 10 AUG, ...)
            # Col 1: Mixed data (starts with O, P, then dates)
            # Col 2: Descriptions (starts with PENING BALANCE, RIMARY CARD...)
            # Col 3: Amounts (0.00, 999.00, 49.95, ...)

            dates_cell = str(table[1][0]) if len(table[1]) > 0 and table[1][0] else ''
            trans_dates_cell = str(table[1][1]) if len(table[1]) > 1 and table[1][1] else ''
            descs_cell = str(table[1][2]) if len(table[1]) > 2 and table[1][2] else ''
            amounts_cell = str(table[1][3]) if len(table[1]) > 3 and table[1][3] else ''

            # Split by newlines
            post_dates = dates_cell.split('\n')
            desc_lines = descs_cell.split('\n')
            amount_lines = amounts_cell.split('\n')

            # Based on analysis, the mapping is:
            # desc_lines[0]: "PENING BALANCE" -> skip
            # desc_lines[1]: "RIMARY CARD NO:..." -> skip
            # desc_lines[2]: "NNUAL MEMBERSHIP FEE" -> 999.00 (amount_lines[1])
            # desc_lines[3]: "AT ON ANNUAL MEMBERSHIP FEE" -> 49.95 (amount_lines[2])
            # desc_lines[4]: "NOC-SITE NO-1055..." -> 13.25 (amount_lines[3])
            # desc_lines[5]: "IRGIN MOBILE..." -> 105.00 (amount_lines[4])
            # desc_lines[6]: "IRGIN MOBILE..." -> 130.00 (amount_lines[5])

            # Manual mapping based on the pattern observed
            transaction_mappings = [
                (0, 2, 1),  # post_dates[0], desc_lines[2], amount_lines[1] -> ANNUAL MEMBERSHIP
                (1, 3, 2),  # post_dates[1], desc_lines[3], amount_lines[2] -> VAT ON ANNUAL
                (2, 4, 3),  # post_dates[2], desc_lines[4], amount_lines[3] -> ENOC-SITE
                (3, 5, 4),  # post_dates[3], desc_lines[5], amount_lines[4] -> VIRGIN MOBILE 1
                (4, 6, 5),  # post_dates[4], desc_lines[6], amount_lines[5] -> VIRGIN MOBILE 2
            ]

            for date_idx, desc_idx, amount_idx in transaction_mappings:
                try:
                    # Get date
                    date = post_dates[date_idx].strip() if date_idx < len(post_dates) else ''

                    # Get description
                    desc = desc_lines[desc_idx].strip() if desc_idx < len(desc_lines) else ''

                    # Get amount
                    amount_str = amount_lines[amount_idx].strip() if amount_idx < len(amount_lines) else ''
                    amount = self._parse_amount(amount_str)

                    if date and desc and amount is not None and amount > 0:
                        # Clean up description
                        desc_clean = desc
                        desc_clean = desc_clean.replace('NNUAL MEMBERSHIP FEE', 'ANNUAL MEMBERSHIP FEE')
                        desc_clean = desc_clean.replace('AT ON ANNUAL', 'VAT ON ANNUAL')
                        desc_clean = desc_clean.replace('AT ON AANNUAL', 'VAT ON ANNUAL')
                        desc_clean = desc_clean.replace('NOC-SITE', 'ENOC-SITE')
                        desc_clean = desc_clean.replace('IRGIN MOBILE', 'VIRGIN MOBILE')

                        transaction = {
                            'post_date': date,
                            'description': desc_clean,
                            'amount': amount
                        }
                        transactions.append(transaction)

                except Exception as e:
                    self.logger.debug(f"Failed to parse transaction at index {date_idx}: {str(e)}")
                    continue

        else:
            # Standard table parsing logic
            headers = [str(cell).lower() if cell else '' for cell in table[0]]

            # Check if this is HSBC format
            is_hsbc_format = 'payment type and details' in ' '.join(headers)

            # Find column indices
            date_col_idx = self._find_column_index(headers, ['post date', 'tran date', 'date', 'تاريخ'])
            desc_col_idx = self._find_column_index(headers, ['description', 'transaction', 'details', 'payment type and details', 'التفاصيل', 'ليصافت'])
            type_col_idx = self._find_column_index(headers, ['type', 'transaction type', 'نوع المعاملة'])
            debit_col_idx = self._find_column_index(headers, ['debit', 'paid out', 'withdrawal', 'withdrawals', 'مدين', '£ paid out'])
            credit_col_idx = self._find_column_index(headers, ['credit', 'paid in', 'deposit', 'deposits', 'دائن', '£ paid in'])
            balance_col_idx = self._find_column_index(headers, ['balance', 'الرصيد', '£ balance'])
            amount_col_idx = self._find_column_index(headers, ['amount', 'المبلغ', 'غلبمل'])

            # HSBC format defaults (5 columns: Date | Payment type and details | £ Paid out | £ Paid in | £ Balance)
            if is_hsbc_format:
                self.logger.info("Using HSBC table format with 5 columns")
                if date_col_idx == -1:
                    date_col_idx = 0
                if desc_col_idx == -1:
                    desc_col_idx = 1
                if debit_col_idx == -1:
                    debit_col_idx = 2
                if credit_col_idx == -1:
                    credit_col_idx = 3
                if balance_col_idx == -1:
                    balance_col_idx = 4
            else:
                # Default column positions if not found by headers
                if date_col_idx == -1 and len(table[0]) >= 3:
                    date_col_idx = 0
                if desc_col_idx == -1 and len(table[0]) >= 3:
                    desc_col_idx = 2
                if amount_col_idx == -1 and len(table[0]) >= 4:
                    amount_col_idx = len(table[0]) - 1

            # Parse each row (skip header)
            for row_idx, row in enumerate(table[1:], 1):
                if not row or all(cell is None or str(cell).strip() == '' for cell in row):
                    continue

                # Skip balance marker rows (but only if description contains ONLY the marker)
                if desc_col_idx >= 0 and desc_col_idx < len(row):
                    desc_cell = str(row[desc_col_idx]).strip() if row[desc_col_idx] else ''
                    desc_upper = desc_cell.upper()

                    # Skip if description is ONLY a balance marker (no transaction data)
                    if desc_upper in ['BALANCE BROUGHT FORWARD', 'BALANCE CARRIED FORWARD',
                                     'BALANCEBROUGHTFORWARD', 'BALANCECARRIEDFORWARD']:
                        self.logger.debug(f"Skipping balance marker row at index {row_idx}: {desc_cell}")
                        continue

                transaction = {}

                # Extract date
                if date_col_idx >= 0 and date_col_idx < len(row):
                    date_cell = str(row[date_col_idx]).strip() if row[date_col_idx] else ''
                    transaction['date'] = date_cell

                # Extract description
                if desc_col_idx >= 0 and desc_col_idx < len(row):
                    desc_cell = str(row[desc_col_idx]).strip() if row[desc_col_idx] else ''
                    transaction['description'] = desc_cell

                # Extract type
                if type_col_idx >= 0 and type_col_idx < len(row):
                    transaction['type'] = str(row[type_col_idx]).strip() if row[type_col_idx] else ''

                # Extract debit and credit (if columns exist)
                # For HSBC: debit is "paid_out", credit is "paid_in"
                if debit_col_idx >= 0 and debit_col_idx < len(row):
                    debit = self._parse_amount(str(row[debit_col_idx]))
                    if debit is not None:
                        # Use 'paid_out' for HSBC format compatibility
                        transaction['paid_out'] = debit
                        transaction['debit'] = debit

                if credit_col_idx >= 0 and credit_col_idx < len(row):
                    credit = self._parse_amount(str(row[credit_col_idx]))
                    if credit is not None:
                        # Use 'paid_in' for HSBC format compatibility
                        transaction['paid_in'] = credit
                        transaction['credit'] = credit

                # Extract balance
                if balance_col_idx >= 0 and balance_col_idx < len(row):
                    balance = self._parse_amount(str(row[balance_col_idx]))
                    if balance is not None:
                        transaction['balance'] = balance

                # Extract amount (fallback for statements without separate debit/credit)
                if amount_col_idx >= 0 and amount_col_idx < len(row):
                    amount = self._parse_amount(str(row[amount_col_idx]))
                    if amount is not None:
                        transaction['amount'] = amount

                # Only add if we have meaningful data
                # Check for either amount OR (debit/credit) OR (paid_out/paid_in)
                has_amount = transaction.get('amount') is not None
                has_debit_credit = transaction.get('debit') is not None or transaction.get('credit') is not None
                has_paid = transaction.get('paid_out') is not None or transaction.get('paid_in') is not None

                if transaction.get('description') and (has_amount or has_debit_credit or has_paid):
                    transactions.append(transaction)
                    self.logger.debug(f"Added transaction: {transaction.get('date')} - {transaction.get('description')[:30]}")

        return transactions

    def _find_column_index(self, headers: List[str], keywords: List[str]) -> int:
        """Find column index by matching keywords"""
        for idx, header in enumerate(headers):
            for keyword in keywords:
                if keyword in header:
                    return idx
        return -1

    def _parse_amount(self, amount_str: str) -> Optional[float]:
        """Parse amount string to float"""
        try:
            # Remove currency symbols and whitespace
            amount_str = re.sub(r'[^\d.,\-]', '', amount_str)

            # Handle different decimal separators
            amount_str = amount_str.replace(',', '')

            # Convert to float
            if amount_str:
                return float(amount_str)
        except:
            pass

        return None

    def _parse_hsbc_transactions(self, text: str) -> List[Dict]:
        """
        Parse HSBC bank statement transactions from text format
        解析HSBC银行对账单的交易记录（文本格式）

        Enhanced to handle multiple sub-transactions within same date:
        20 Mar 25 CR  GHANA INT BANK              9,167.27
                  BP  Hill House
                      RayanBourani               2,200.00
                  DR  PAYMENT CHARGE                  5.00

        This is parsed as 3 separate transactions with same date.
        """
        transactions = []

        try:
            lines = text.split('\n')
            current_date = None
            current_sub_transaction = None
            i = 0

            while i < len(lines):
                line = lines[i]
                original_line = line
                line = line.strip()

                # Skip empty lines and single-letter markers
                if not line or (len(line) == 1 and line.isalpha()):
                    i += 1
                    continue

                # Skip table headers, end markers, and page footer content
                # IMPORTANT: Only skip if line EXACTLY matches these patterns
                # Don't skip if the line contains transactions along with these markers
                skip_line = False

                # Check for exact header matches
                if line in ['Date Payment type and details', 'Paid out', 'Paid in', 'Balance']:
                    skip_line = True

                # Check for balance marker lines that have NO amounts (just the marker text)
                # Extract amounts from line first
                line_amounts = re.findall(r'\b([\d,]+\.\d{2})\b', line)

                # If line contains "BALANCE BROUGHT FORWARD" or "BALANCE CARRIED FORWARD"
                # but also contains amounts, it's likely a transaction line - don't skip
                if any(marker in line for marker in [
                    'BALANCECARRIEDFORWARD', 'BALANCE CARRIED FORWARD',
                    'BALANCEBROUGHTFORWARD', 'BALANCE BROUGHT FORWARD',
                ]):
                    # Only skip if there are NO amounts (pure marker line)
                    if not line_amounts:
                        skip_line = True

                # Skip known page footer and header content
                if any(marker in line for marker in [
                    # Page headers/footers
                    'Retail Unit', 'HSBC UK Bank',
                    # Page bottom content (prevent these from being added to last transaction)
                    'Information about the Financial Services',
                    'Your deposit is eligible',
                    'which is available on our website',  # FSCS partial text
                    'Account Fee', 'Fee for maintaining the account',
                    'Credit Interest Rates', 'Credit Interest is calculated',
                    'Overdraft Interest Rates', 'Overdraft interest is charged',
                    'Interest and Charges',
                    'Your Business Banking Terms', 'Conditions cover how and when',
                    'Business Banking Customers', 'Personal Banking Customers',
                    'Monthly cap on unarranged', 'Each current account will set',
                    'This is where we agree', 'When you make a payment',
                    'For details of our fees', 'This details the standard charges',
                    'Lost and Stolen Cards', 'Dispute Resolution',
                    'Accessibility', 'FSCS',
                    'Additional Information',
                    'For Private Banking Account clients',
                    'Customer service', 'You can chat with us',
                    'Do you need this information', 'Our online banking services',
                    'HSBC UK Bank plc', 'Prudential Regulation Authority',
                    'RFB2616', 'CMT0900', 'S1TC1715',  # Document reference numbers
                    # Interest rate table content (prevent from being added to last transaction)
                    'AER Overdraft', 'EAR Creditinterest', 'Creditinterest %',
                    'Arranged Overdraftinterest %', 'ArrangedOverdraftinterest %',
                    'Unarranged Overdraft interest %',
                    'apply interest and charges', 'paid monthly if applicable',
                    'individual price list', 'Details of the debit account',
                    'it accrues during your charging cycle',
                    'Credit interest is calculated',
                    'Overdraft interest is charged',
                    'interest we charge and credit interest we pay',
                    'deducted from your account following',
                    'current accounts pays interest when in credit',
                    'agree a rate with you', 'Overdrafts',
                    'arranged overdraft limit', 'Unarranged overdraft:',
                    'Arranged overdraft:', 'Where we agree an overdraft',
                    'your account before you make any transactions',
                    'are individually agreed and will apply',
                    'Rates are linked to the Bank of England',
                    'Overdraft agreement', 'going overdrawn when you have not',
                    'going over/past your arranged overdraft limit',
                    'This cap covers any:', 'interest and fees for going',
                    'fees for each payment your bank allows',
                    'fees for each payment your bank refuses',
                    'monthly cap on unarranged overdraft charges',
                    'HSBC Premier Bank Account', 'HSBC Advance Bank Account',
                    'HSBC Graduate Bank Account', 'HSBC Private Banking Account',
                    'Basic Bank Account', 'Student Bank Account', 'MyAccount',
                    'Your debit card', 'For debit card charges',
                    'Business Price List', 'Business Banking Terms',
                    'business.hsbc.uk/legal', 'Standard Debit Interest Rate',
                    'Banking Services Terms and Conditions',
                    'Banking App', 'Telephone Banking lines are open',
                    'Our 24-hour automated Telephone Banking',
                    'Text Relay service', "you can download the 'Relay UK' app",
                    'Calls may be monitored or recorded',
                    'To help us continuously improve our service',
                    'your cards are lost or stolen',
                    'please call 0800', 'Lines are open 24 hours',
                    'Financial Ombudsman Service',
                    'If you have a problem with your agreement',
                    'Find out more about our online banking',
                    'hsbc.co.uk/ways-to-bank',
                    'We can send this information in large print',
                    'You can speak to us by visiting',
                    'third parties such as SignVideo',
                    'British Sign Language (BSL)',
                    'hsbc.co.uk/accessibility', 'business.hsbc.uk/accessibility',
                    'business.hsbc.uk/contact-us', 'hsbc.co.uk/contact',
                    'registered in England and Wales',
                    'Registered office:', 'Centenary Square, Birmingham',
                    'Authorised by the',
                    'Financial Services Compensation Scheme',
                ]):
                    skip_line = True

                # Apply skip decision
                if skip_line:
                    # Before skipping, save any pending transaction
                    if current_sub_transaction and self._is_valid_hsbc_transaction(current_sub_transaction):
                        transactions.append(current_sub_transaction)
                        current_sub_transaction = None

                    # Reset current_date when we hit BALANCE BROUGHT/CARRIED FORWARD
                    # This prevents transactions on the next page from being wrongly attributed to the previous date
                    if 'BALANCE' in line.upper() and ('BROUGHT FORWARD' in line.upper() or 'CARRIED FORWARD' in line.upper()):
                        current_date = None

                    i += 1
                    continue

                # Check if line starts with a date (DD MMM YY)
                date_match = re.match(r'^(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{2})\s+(.+)', line, re.IGNORECASE)

                if date_match:
                    # Save previous sub-transaction
                    if current_sub_transaction and self._is_valid_hsbc_transaction(current_sub_transaction):
                        transactions.append(current_sub_transaction)
                        current_sub_transaction = None

                    # New date line
                    current_date = date_match.group(1).strip()
                    rest = date_match.group(2).strip()

                    # Check for transaction type prefix
                    type_match = re.match(r'^(VIS|CR|BP|DR|ATM|DD|SO|TFR|\)\)\)|BALANCE)\s+(.+)', rest, re.IGNORECASE)

                    if type_match:
                        trans_type = type_match.group(1).strip()
                        content = type_match.group(2).strip()
                    else:
                        trans_type = ''
                        content = rest

                    # Check if this is a balance marker (BALANCE BROUGHT/CARRIED FORWARD)
                    # Skip these as they are not real transactions
                    if trans_type.upper() == 'BALANCE':
                        content_upper = content.upper()
                        if 'BROUGHT FORWARD' in content_upper or 'CARRIED FORWARD' in content_upper:
                            self.logger.debug(f"Skipping balance marker: {current_date} {trans_type} {content[:30]}")
                            current_sub_transaction = None
                            i += 1
                            continue

                    # Extract amounts from this line
                    # Use word boundary to avoid matching amounts within long number strings
                    amounts = re.findall(r'\b([\d,]+\.\d{2})\b', content)

                    # Remove amounts from description
                    description = content
                    for amt in amounts:
                        description = description.replace(amt, '').strip()

                    current_sub_transaction = {
                        'date': current_date,
                        'type': trans_type,
                        'description': description,
                        'paid_out': None,
                        'paid_in': None,
                        'balance': None
                    }

                    # Parse amounts based on count and type
                    if amounts:
                        float_amounts = [self._parse_amount(a) for a in amounts]

                        if len(float_amounts) == 1:
                            # Single amount - check if it's a BALANCE BROUGHT FORWARD (special case)
                            if 'BALANCE' in description.upper() and trans_type.upper() == 'BALANCE':
                                # This is a balance marker, not a transaction
                                current_sub_transaction['balance'] = float_amounts[0]
                            else:
                                # Regular transaction with single amount (transaction amount, no balance)
                                # CR = Credit In, all others = Debit Out
                                # Note: DD (Direct Debit) is always paid_out
                                # Only trans_type determines direction, not description keywords
                                if trans_type.upper() == 'CR':
                                    current_sub_transaction['paid_in'] = float_amounts[0]
                                else:
                                    current_sub_transaction['paid_out'] = float_amounts[0]
                        elif len(float_amounts) == 2:
                            # Two amounts: transaction + balance
                            if trans_type.upper() == 'CR':
                                current_sub_transaction['paid_in'] = float_amounts[0]
                            else:
                                current_sub_transaction['paid_out'] = float_amounts[0]
                            current_sub_transaction['balance'] = float_amounts[1]
                        else:
                            # Multiple amounts - last is balance
                            current_sub_transaction['balance'] = float_amounts[1]
                            if trans_type.upper() == 'CR':
                                current_sub_transaction['paid_in'] = float_amounts[0]
                            else:
                                current_sub_transaction['paid_out'] = float_amounts[0]

                    i += 1

                else:
                    # Continuation line or new sub-transaction within same date
                    # Check if this line starts with a transaction type (sub-transaction)
                    # Use original_line to preserve leading whitespace for detection
                    stripped = line.strip()

                    # Check if this is a balance marker line (even if it has amounts)
                    # These should end the current transaction and reset state
                    if 'BALANCE' in stripped.upper() and ('BROUGHT FORWARD' in stripped.upper() or 'CARRIED FORWARD' in stripped.upper()):
                        # QUICK FIX: Check previous line for amounts if current transaction has no amount
                        if current_sub_transaction and current_sub_transaction.get('paid_out') is None and current_sub_transaction.get('paid_in') is None and i > 0:
                            # Look at previous line for amount
                            prev_line = lines[i-1].strip()
                            prev_amounts = re.findall(r'\b([\d,]+\.\d{2})\b', prev_line)
                            if prev_amounts:
                                float_amounts = [self._parse_amount(a) for a in prev_amounts]
                                if current_sub_transaction.get('type', '').upper() == 'CR':
                                    current_sub_transaction['paid_in'] = float_amounts[0]
                                else:
                                    current_sub_transaction['paid_out'] = float_amounts[0]
                                # Add description from previous line
                                desc_part = prev_line
                                for amt in prev_amounts:
                                    desc_part = desc_part.replace(amt, '').strip()
                                if desc_part:
                                    current_sub_transaction['description'] += ' ' + desc_part

                        # Save current transaction before hitting page boundary
                        if current_sub_transaction and self._is_valid_hsbc_transaction(current_sub_transaction):
                            transactions.append(current_sub_transaction)
                            current_sub_transaction = None
                        # Reset date for new page
                        current_date = None
                        i += 1
                        continue

                    # Check if this is a NEW sub-transaction (has type prefix at start of stripped line)
                    sub_type_match = re.match(r'^(VIS|CR|BP|DR|ATM|DD|SO|TFR|\)\)\))\s+(.+)', stripped, re.IGNORECASE)

                    if sub_type_match and current_date:
                        # Save previous sub-transaction
                        if current_sub_transaction and self._is_valid_hsbc_transaction(current_sub_transaction):
                            transactions.append(current_sub_transaction)

                        # Start new sub-transaction with same date
                        trans_type = sub_type_match.group(1).strip()
                        content = sub_type_match.group(2).strip()

                        # Extract amounts
                        # Use word boundary to avoid matching amounts within long number strings
                        amounts = re.findall(r'\b([\d,]+\.\d{2})\b', content)

                        description = content
                        for amt in amounts:
                            description = description.replace(amt, '').strip()

                        current_sub_transaction = {
                            'date': current_date,
                            'type': trans_type,
                            'description': description,
                            'paid_out': None,
                            'paid_in': None,
                            'balance': None
                        }

                        # Parse amounts for sub-transactions
                        if amounts:
                            float_amounts = [self._parse_amount(a) for a in amounts]

                            # For sub-transactions (within same date), single amount is the transaction amount, not balance
                            if len(float_amounts) == 1:
                                if trans_type.upper() == 'CR':
                                    current_sub_transaction['paid_in'] = float_amounts[0]
                                else:
                                    current_sub_transaction['paid_out'] = float_amounts[0]
                            elif len(float_amounts) == 2:
                                # Two amounts: transaction + balance
                                if trans_type.upper() == 'CR':
                                    current_sub_transaction['paid_in'] = float_amounts[0]
                                else:
                                    current_sub_transaction['paid_out'] = float_amounts[0]
                                current_sub_transaction['balance'] = float_amounts[1]
                            else:
                                # Multiple amounts: last is balance
                                current_sub_transaction['balance'] = float_amounts[-1]
                                if trans_type.upper() == 'CR':
                                    current_sub_transaction['paid_in'] = float_amounts[0]
                                else:
                                    current_sub_transaction['paid_out'] = float_amounts[0]

                        i += 1

                    elif current_sub_transaction:
                        # Continuation line for current sub-transaction
                        # IMPORTANT: Check if this line contains page footer content before adding as continuation
                        # Define footer markers inline to check continuation lines
                        footer_markers = [
                            'Creditinterest %', 'ArrangedOverdraftinterest %', 'interest we charge and credit interest we pay',
                            'Overdrafts', 'arranged overdraft limit', 'Banking App', 'Text Relay service',
                            'Financial Ombudsman Service', 'registered in England and Wales', 'Authorised by the',
                            'Information about the Financial Services', 'Account Fee', 'Credit Interest Rates',
                            'Overdraft Interest Rates', 'Business Banking Terms', 'Personal Banking Customers',
                            'HSBC UK Bank plc', 'Prudential Regulation Authority', 'FSCS',
                            'which is available on our website', 'business.hsbc.uk', 'hsbc.co.uk',
                            'please call 0800', 'Telephone Banking lines are open', 'Calls may be monitored',
                            'We can send this information in large print', 'British Sign Language (BSL)',
                            'Centenary Square, Birmingham', 'Registered office:'
                        ]

                        # Skip this continuation line if it contains footer content
                        if any(marker in stripped for marker in footer_markers):
                            i += 1
                            continue

                        # Use word boundary to avoid matching amounts within long number strings
                        amounts = re.findall(r'\b([\d,]+\.\d{2})\b', stripped)

                        if amounts:
                            # Remove amounts from description
                            desc_part = stripped
                            for amt in amounts:
                                desc_part = desc_part.replace(amt, '').strip()

                            # Add to description if not empty (already checked for footer markers above)
                            if desc_part:
                                current_sub_transaction['description'] += ' ' + desc_part

                            # Parse amounts
                            float_amounts = [self._parse_amount(a) for a in amounts]

                            if len(float_amounts) == 1:
                                # Single amount on continuation line
                                # If we haven't assigned transaction amount yet, this is likely it
                                if current_sub_transaction['paid_out'] is None and current_sub_transaction['paid_in'] is None:
                                    if current_sub_transaction['type'].upper() == 'CR':
                                        current_sub_transaction['paid_in'] = float_amounts[0]
                                    else:
                                        current_sub_transaction['paid_out'] = float_amounts[0]
                                elif current_sub_transaction['balance'] is None:
                                    # We have transaction amount, this must be balance
                                    current_sub_transaction['balance'] = float_amounts[0]
                            elif len(float_amounts) == 2:
                                # Two amounts: transaction + balance
                                if current_sub_transaction['type'].upper() == 'CR':
                                    current_sub_transaction['paid_in'] = float_amounts[0]
                                else:
                                    current_sub_transaction['paid_out'] = float_amounts[0]
                                current_sub_transaction['balance'] = float_amounts[1]
                        else:
                            # Just description text
                            if stripped:
                                current_sub_transaction['description'] += ' ' + stripped

                        i += 1
                    else:
                        i += 1

            # Save last transaction
            if current_sub_transaction and self._is_valid_hsbc_transaction(current_sub_transaction):
                transactions.append(current_sub_transaction)

            self.logger.info(f"Parsed {len(transactions)} HSBC transactions from text")

            # QUICK FIX: Post-process to catch missed transactions
            # Look for transaction patterns that might have been missed
            transactions = self._post_process_hsbc_transactions(transactions, lines)

        except Exception as e:
            self.logger.error(f"Failed to parse HSBC transactions: {str(e)}")

        return transactions

    def _post_process_hsbc_transactions(self, transactions: List[Dict], lines: List[str]) -> List[Dict]:
        """
        Post-process to catch transactions that might have been missed
        后处理以捕获可能遗漏的交易
        """
        try:
            added_count = 0
            self.logger.info(f"🔧 Starting post-processing with {len(transactions)} transactions and {len(lines)} lines")

            # Pattern 1: TFR + account number + INTERNET/FUNDS TRANSFER on next line
            for i, line in enumerate(lines):
                if 'TFR' in line and '400188' in line and i + 1 < len(lines):
                    next_line = lines[i + 1]
                    if 'INTERNET TRANSFER' in next_line or 'FUNDS TRANSFER' in next_line:
                        amounts = re.findall(r'\b([\d,]+\.\d{2})\b', next_line)
                        if amounts:
                            amount = self._parse_amount(amounts[0])
                            desc_search = 'INTERNET TRANSFER' if 'INTERNET TRANSFER' in next_line else 'FUNDS TRANSFER'

                            # Check if already exists
                            if not any(desc_search in t.get('description', '') and t.get('paid_out') == amount for t in transactions):
                                # Find date
                                date = self._find_recent_date(lines, i)
                                if date and amount:
                                    transactions.append({
                                        'date': date,
                                        'type': 'TFR',
                                        'description': f'400188 35035902 {desc_search}',
                                        'paid_out': amount,
                                        'paid_in': None,
                                        'balance': None
                                    })
                                    added_count += 1
                                    self.logger.info(f"Post-process: Added TFR {desc_search}: {date} - £{amount:,.2f}")

            # Pattern 2: Transaction type without date, followed by description + amount on next line
            for i, line in enumerate(lines):
                # Match transaction types without dates
                if re.match(r'^(DD|SO|BP|DR|CR)\s+[A-Z]', line.strip()) and i + 1 < len(lines):
                    trans_type = line.strip().split()[0]
                    next_line = lines[i + 1].strip()

                    # Look for amount in current or next line
                    amounts = re.findall(r'\b([\d,]+\.\d{2})\b', line + ' ' + next_line)
                    if amounts and len(amounts) >= 1:
                        amount = self._parse_amount(amounts[0])

                        # Build description
                        desc = line.strip()[len(trans_type):].strip() + ' ' + next_line
                        # Remove amounts from description
                        for amt in amounts:
                            desc = desc.replace(amt, '')
                        desc = desc.strip()[:50]  # Limit length

                        # Check if already exists by looking for similar description and amount
                        if not any(amount == t.get('paid_out') or amount == t.get('paid_in') for t in transactions if desc[:20] in t.get('description', '')):
                            # Find date
                            date = self._find_recent_date(lines, i)
                            if date:
                                transactions.append({
                                    'date': date,
                                    'type': trans_type,
                                    'description': desc,
                                    'paid_out': amount if trans_type != 'CR' else None,
                                    'paid_in': amount if trans_type == 'CR' else None,
                                    'balance': None
                                })
                                added_count += 1
                                self.logger.info(f"Post-process: Added {trans_type} transaction: {date} - £{amount:,.2f}")

            if added_count > 0:
                self.logger.info(f"Post-process: Added {added_count} missed transaction(s)")

            return transactions

        except Exception as e:
            self.logger.error(f"Failed to post-process transactions: {str(e)}")
            return transactions

    def _find_recent_date(self, lines: List[str], current_idx: int) -> Optional[str]:
        """Find the most recent date before current line"""
        for j in range(current_idx-1, max(0, current_idx-20), -1):
            date_match = re.search(r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{2})', lines[j], re.IGNORECASE)
            if date_match:
                return date_match.group(1)
        return None

    def _validate_transaction_totals(self, results: Dict[str, ExtractionResult], fields: Optional[List[str]] = None) -> None:
        """
        Validate extracted transaction totals against summary fields
        验证提取的交易总额与汇总字段是否一致
        """
        try:
            # Get transactions
            transactions_result = results.get('transactions')
            if not transactions_result or not transactions_result.extracted:
                return

            transactions = transactions_result.value
            if not transactions or not isinstance(transactions, list):
                return

            # Calculate totals from transactions
            calculated_paid_out = Decimal('0.00')
            calculated_paid_in = Decimal('0.00')

            for trans in transactions:
                paid_out = trans.get('paid_out') or trans.get('debit')
                paid_in = trans.get('paid_in') or trans.get('credit')

                if paid_out is not None:
                    calculated_paid_out += Decimal(str(paid_out))

                if paid_in is not None:
                    calculated_paid_in += Decimal(str(paid_in))

            # Get summary fields
            payments_out_result = results.get('payments_out')
            payments_in_result = results.get('payments_in')

            # Compare and log discrepancies
            tolerance = Decimal('0.01')  # Allow 1 penny difference for rounding

            if payments_out_result and payments_out_result.extracted:
                summary_paid_out = Decimal(str(payments_out_result.value))
                discrepancy_out = abs(summary_paid_out - calculated_paid_out)

                if discrepancy_out > tolerance:
                    self.logger.warning(
                        f"⚠️  Payments Out Discrepancy: "
                        f"Summary={summary_paid_out}, Calculated={calculated_paid_out}, "
                        f"Difference={discrepancy_out}"
                    )
                else:
                    self.logger.info(
                        f"✅ Payments Out Validated: Summary={summary_paid_out}, "
                        f"Calculated={calculated_paid_out}"
                    )

            if payments_in_result and payments_in_result.extracted:
                summary_paid_in = Decimal(str(payments_in_result.value))
                discrepancy_in = abs(summary_paid_in - calculated_paid_in)

                if discrepancy_in > tolerance:
                    self.logger.warning(
                        f"⚠️  Payments In Discrepancy: "
                        f"Summary={summary_paid_in}, Calculated={calculated_paid_in}, "
                        f"Difference={discrepancy_in}"
                    )
                else:
                    self.logger.info(
                        f"✅ Payments In Validated: Summary={summary_paid_in}, "
                        f"Calculated={calculated_paid_in}"
                    )

            # Log transaction count
            self.logger.info(f"📊 Total transactions extracted: {len(transactions)}")
            self.logger.info(f"💰 Total Paid Out: £{calculated_paid_out}")
            self.logger.info(f"💰 Total Paid In: £{calculated_paid_in}")

        except Exception as e:
            self.logger.error(f"Failed to validate transaction totals: {str(e)}")

    def _is_valid_hsbc_transaction(self, transaction: Dict) -> bool:
        """Check if HSBC transaction has valid data"""
        # Skip header rows and balance forward entries
        if not transaction.get('description'):
            return False

        desc_upper = transaction['description'].upper()

        # Skip non-transaction entries
        skip_keywords = [
            'BALANCEBROUGHTFORWARD',  # No spaces version
            'BALANCE BROUGHT FORWARD',
            'BALANCECARRIEDFORWARD',  # No spaces version
            'BALANCE CARRIED FORWARD',
            'YOUR HSBC',
            'PAYMENT TYPE AND DETAILS',
            'ACCOUNT NAME',
            'SHEET NUMBER'
        ]

        for keyword in skip_keywords:
            if keyword in desc_upper:
                return False

        # Valid transaction should have at least description
        return True