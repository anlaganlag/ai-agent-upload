"""
Core document processor that orchestrates extraction
"""
import os
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
import logging
import time

from adapters.text_adapter import TextAdapter
from adapters.vision_adapter import VisionAdapter
from adapters.multilingual_adapter import MultilingualAdapter
from adapters.base import ExtractionResult


@dataclass
class ProcessingResult:
    """Complete processing result with metadata"""
    success: bool
    fields: Dict[str, Dict[str, Any]]
    summary: Dict[str, Any]
    metadata: Dict[str, Any]
    errors: List[Dict[str, Any]] = None


class DocumentProcessor:
    """Main document processing orchestrator"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.text_adapter = TextAdapter()
        self.multilingual_adapter = MultilingualAdapter()
        self.vision_adapter = VisionAdapter()

        # File type mappings
        self.file_type_mapping = {
            '.pdf': 'pdf',
            '.jpg': 'image',
            '.jpeg': 'image',
            '.png': 'image',
            '.gif': 'image',
            '.xlsx': 'excel',
            '.xls': 'excel',
            '.csv': 'csv'
        }

    async def extract(
        self,
        file_content: bytes,
        filename: str,
        fields: List[str],
        processing_level: str = "auto",
        options: Optional[Dict[str, Any]] = None
    ) -> ProcessingResult:
        """
        Main extraction method

        Args:
            file_content: Raw file content
            filename: Original filename (for type detection)
            fields: List of fields to extract
            processing_level: "auto", "text", or "vision"
            options: Additional extraction options

        Returns:
            ProcessingResult with extracted data and metadata
        """
        start_time = time.time()
        options = options or {}

        # Detect file type
        file_type = self._detect_file_type(filename)
        if not file_type:
            return self._error_result(f"Unsupported file type: {filename}")

        # Add file type to options
        options['file_type'] = file_type

        # Process based on level
        try:
            # Check if auto detection is requested
            self.logger.info(f"Processing with fields: {fields}, options: {options}")
            if fields == ['auto'] or options.get('auto_detect'):
                self.logger.info(f"Entering auto detection mode for {file_type}")
                # Force auto processing for automatic field detection
                results, methods_used = await self._process_auto(
                    file_content, fields, file_type, options
                )
            elif processing_level == "text":
                results = await self._process_with_text(file_content, fields, options)
                methods_used = ["text_extraction"]

            elif processing_level == "vision":
                results = await self._process_with_vision(file_content, fields, options)
                methods_used = ["vision_api"]

            else:  # auto processing level with specific fields
                results, methods_used = await self._process_auto(
                    file_content, fields, file_type, options
                )

            # Build final result
            return self._build_result(
                results=results,
                fields=fields,
                methods_used=methods_used,
                processing_time=time.time() - start_time,
                file_info={
                    'filename': filename,
                    'file_type': file_type,
                    'size_bytes': len(file_content)
                }
            )

        except Exception as e:
            self.logger.error(f"Processing failed: {str(e)}")
            return self._error_result(str(e))

    async def _process_with_text(
        self,
        content: bytes,
        fields: List[str],
        options: Dict[str, Any]
    ) -> Dict[str, ExtractionResult]:
        """Process using text extraction only"""
        return await self.text_adapter.extract(content, fields, options)

    async def _process_with_vision(
        self,
        content: bytes,
        fields: List[str],
        options: Dict[str, Any]
    ) -> Dict[str, ExtractionResult]:
        """Process using vision API only"""
        return await self.vision_adapter.extract(content, fields, options)

    async def _process_auto(
        self,
        content: bytes,
        fields: List[str],
        file_type: str,
        options: Dict[str, Any]
    ) -> Tuple[Dict[str, ExtractionResult], List[str]]:
        """
        Automatic processing with fallback

        Returns:
            Tuple of (results, methods_used)
        """
        methods_used = []

        # Special handling for 'auto' field detection
        self.logger.info(f"_process_auto called with fields: {fields}")
        if fields == ['auto']:
            self.logger.info(f"Auto detection activated for {file_type}")
            # For PDFs and text-capable formats, use text extraction with smart field detection
            if file_type in ['pdf', 'excel', 'csv']:
                # First extract text to understand document content
                text_content = await self._extract_text_content(content, file_type, options)
                self.logger.info(f"Extracted text length: {len(text_content)}")

                # Detect document type based on text content
                detected_fields = self._detect_fields_from_text(text_content)
                self.logger.info(f"Detected fields: {detected_fields}")

                # Extract using appropriate adapter based on detected fields
                if 'transactions' in detected_fields:
                    # Use multilingual adapter for bank statements with transactions
                    self.logger.info("Bank statement detected, using multilingual adapter")
                    text_results = await self.multilingual_adapter.extract(content, detected_fields, options)
                    methods_used.append("multilingual_extraction")
                else:
                    # Use text adapter for other documents
                    text_results = await self.text_adapter.extract(content, detected_fields, options)
                    methods_used.append("text_extraction")

                # Check if we need vision for missing fields or better quality
                missing_fields = self._get_missing_fields(text_results)
                if missing_fields and file_type != 'csv':  # CSV doesn't work with vision
                    # Only try vision for images, not raw PDF bytes
                    self.logger.info(f"Some fields missing from text extraction: {missing_fields}")

                return text_results, methods_used
            else:
                # For images, use vision API with auto detection
                results = await self.vision_adapter.extract(content, fields, options)
                return results, ["vision_api"]

        # Normal field extraction (non-auto mode)
        # For images, go directly to vision
        if file_type == 'image':
            results = await self.vision_adapter.extract(content, fields, options)
            return results, ["vision_api"]

        # For text-capable formats, try text extraction first
        if file_type in ['pdf', 'excel', 'csv']:
            # Check if transactions field is requested - use multilingual adapter for bank statements
            if 'transactions' in fields:
                self.logger.info("Transactions field detected, using multilingual adapter")
                text_results = await self.multilingual_adapter.extract(content, fields, options)
                methods_used.append("multilingual_extraction")
            else:
                # Try text extraction
                text_results = await self.text_adapter.extract(content, fields, options)
                methods_used.append("text_extraction")

            # Check completeness
            missing_fields = self._get_missing_fields(text_results)

            if not missing_fields:
                # All fields extracted successfully
                return text_results, methods_used

            # Some fields missing - for PDF/Excel, we can't use vision directly on raw bytes
            # Would need to convert to image first
            self.logger.info(f"Text extraction incomplete, missing: {missing_fields}")
            return text_results, methods_used

        # Unknown type, try vision
        results = await self.vision_adapter.extract(content, fields, options)
        return results, ["vision_api"]

    def _detect_file_type(self, filename: str) -> Optional[str]:
        """Detect file type from filename"""
        _, ext = os.path.splitext(filename.lower())
        return self.file_type_mapping.get(ext)

    def _get_missing_fields(self, results: Dict[str, ExtractionResult]) -> List[str]:
        """Get list of fields that were not successfully extracted"""
        missing = []
        for field_name, result in results.items():
            if not result.extracted or result.value is None:
                missing.append(field_name)
        return missing

    def _build_result(
        self,
        results: Dict[str, ExtractionResult],
        fields: List[str],
        methods_used: List[str],
        processing_time: float,
        file_info: Dict[str, Any]
    ) -> ProcessingResult:
        """Build the final processing result"""
        # Convert ExtractionResult objects to dicts
        fields_dict = {}
        extracted_count = 0
        total_confidence = 0.0
        errors = []

        # Use actual results keys instead of original fields list (to handle 'auto' mode)
        actual_fields = list(results.keys()) if results else fields

        for field in actual_fields:
            if field in results:
                result = results[field]
                fields_dict[field] = {
                    'value': result.value,
                    'extracted': result.extracted,
                    'confidence': result.confidence,
                    'method': result.method,
                    'error': result.error,
                    'warning': result.warning
                }

                if result.extracted:
                    extracted_count += 1
                    total_confidence += result.confidence

                if result.error:
                    errors.append({
                        'field': field,
                        'error': result.error
                    })
            else:
                # Field not in results
                fields_dict[field] = {
                    'value': None,
                    'extracted': False,
                    'confidence': 0.0,
                    'method': None,
                    'error': 'Field not processed'
                }
                errors.append({
                    'field': field,
                    'error': 'Field not processed'
                })

        # Calculate summary statistics
        extraction_rate = extracted_count / len(actual_fields) if actual_fields else 0.0
        avg_confidence = total_confidence / extracted_count if extracted_count > 0 else 0.0

        return ProcessingResult(
            success=extraction_rate > 0.3,  # Consider success if at least 30% of fields are extracted
            fields=fields_dict,
            summary={
                'total_fields': len(actual_fields),
                'extracted_fields': extracted_count,
                'extraction_rate': round(extraction_rate, 2),
                'avg_confidence': round(avg_confidence, 2)
            },
            metadata={
                'processing_time_ms': round(processing_time * 1000, 2),
                'methods_used': methods_used,
                'file_info': file_info,
                'fallback_triggered': len(methods_used) > 1
            },
            errors=errors if errors else None
        )

    async def _extract_text_content(self, content: bytes, file_type: str, options: Dict[str, Any]) -> str:
        """Extract raw text content from document for analysis"""
        import pdfplumber
        import pandas as pd
        import io

        text = ""
        try:
            if file_type == 'pdf':
                with pdfplumber.open(io.BytesIO(content)) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"

            elif file_type in ['xlsx', 'xls']:
                excel_file = pd.ExcelFile(io.BytesIO(content))
                for sheet_name in excel_file.sheet_names:
                    df = pd.read_excel(excel_file, sheet_name=sheet_name)
                    text += f"Sheet: {sheet_name}\n"
                    text += df.to_string(index=False) + "\n\n"

            elif file_type == 'csv':
                csv_string = content.decode('utf-8', errors='ignore')
                text = csv_string

        except Exception as e:
            self.logger.error(f"Failed to extract text content: {str(e)}")

        return text

    def _detect_fields_from_text(self, text: str) -> List[str]:
        """Detect which fields to extract based on document content"""
        text_lower = text.lower()

        # Check for Arabic IBAN documents
        arabic_iban_keywords = ['آيبان', 'الآيبان', 'رقم الآيبان', 'الحساب', 'البنك', 'سويفت']
        if any(keyword in text for keyword in arabic_iban_keywords):
            # Arabic IBAN document detected
            self.logger.info("Detected Arabic IBAN document")
            return ['iban', 'swift_code', 'bank_name', 'account_holder']

        # Define document patterns and their associated fields
        # Check bank statement FIRST (before invoice) to avoid misclassification
        if ('statement' in text_lower and ('balance' in text_lower or 'transaction' in text_lower)) or \
           ('card account' in text_lower and 'opening balance' in text_lower) or \
           'statement of card account' in text_lower or \
           ('opening balance' in text_lower and 'post date' in text_lower):
            # Bank statement / Credit card statement
            self.logger.info("Detected bank statement")
            return ['card_account_number', 'statement_period', 'opening_balance', 'closing_balance', 'transactions']

        elif 'iban' in text_lower or 'swift' in text_lower or 'bic' in text_lower:
            # IBAN document - bank_address is optional
            return ['iban', 'swift_code', 'bank_name', 'account_holder']

        elif 'invoice' in text_lower or ('bill' in text_lower and 'statement' not in text_lower):
            # Invoice - but exclude if it's a statement
            return ['invoice_number', 'date', 'total_amount', 'vendor_name', 'customer_name', 'tax_amount']

        elif 'receipt' in text_lower or 'payment' in text_lower:
            # Receipt
            return ['receipt_number', 'date', 'total_amount', 'payment_method', 'merchant_name']

        else:
            # Default fields for unknown documents
            return ['date', 'total_amount', 'reference_number', 'description', 'email', 'phone']

    def _error_result(self, error_message: str) -> ProcessingResult:
        """Create an error result"""
        return ProcessingResult(
            success=False,
            fields={},
            summary={
                'total_fields': 0,
                'extracted_fields': 0,
                'extraction_rate': 0.0,
                'avg_confidence': 0.0
            },
            metadata={
                'error': error_message
            },
            errors=[{'message': error_message}]
        )