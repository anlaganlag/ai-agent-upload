"""
Multilingual text extraction adapter with field mapping
轻量级多语言文本提取适配器
"""
import re
from typing import Dict, Any, List, Optional
import logging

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
            }
        }

    async def extract(
        self,
        content: bytes,
        fields: List[str],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, ExtractionResult]:
        """Extract fields using multilingual patterns"""

        # Decode content to text
        try:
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
                # Search with IGNORECASE and MULTILINE flags
                match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
                if match:
                    value = match.group(1).strip()
                    # Clean and validate the value
                    cleaned = self._clean_value(value, field_name)
                    if cleaned:
                        self.logger.info(f"Found {field_name} using pattern: {pattern[:50]}...")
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

        elif 'amount' in field_name.lower() or 'total' in field_name.lower():
            # Extract numeric value
            value = re.sub(r'[^\d.,]', '', value)
            value = value.replace(',', '')
            try:
                return float(value)
            except:
                pass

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