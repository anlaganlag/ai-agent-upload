"""
Vision API adapter for processing documents using GPT-4 Vision
"""
import base64
import json
from typing import Dict, Any, List, Optional
import logging

from openai import AsyncOpenAI

from .base import BaseAdapter, ExtractionResult
from config.settings import settings


class VisionAdapter(BaseAdapter):
    """Adapter for processing documents using OpenAI's GPT-4 Vision API"""

    # Document type templates for intelligent extraction
    DOCUMENT_TEMPLATES = {
        "iban_document": {
            "keywords": ["IBAN", "Swift", "BIC", "Bank", "Account Number", "International Bank"],
            "fields": ["iban", "swift_code", "bank_name", "account_holder", "bank_address"],
            "prompt": """Analyze this IBAN document (may be in Arabic or English) and extract:
- iban: The IBAN number (look for patterns like SA03... or text after آيبان/رقم الآيبان/IBAN)
- swift_code: SWIFT/BIC code (look for patterns like GULFSARIXXX or text after سويفت/SWIFT)
- bank_name: Bank name (after البنك/Bank Name)
- account_holder: Account holder name (after صاحب الحساب/Account Holder)
- bank_address: Bank address if present

For Arabic documents, look for:
- آيبان or رقم الآيبان for IBAN
- سويفت or رمز السويفت for SWIFT
- اسم البنك for bank name
- صاحب الحساب or اسم صاحب الحساب for account holder

Extract actual values only, set to null if not found."""
        },
        "invoice": {
            "keywords": ["Invoice", "Bill", "Total", "Amount Due", "Invoice Number", "发票"],
            "fields": ["invoice_number", "date", "total_amount", "vendor_name", "customer_name", "items", "tax_amount"],
            "prompt": """分析这份发票，提取以下信息：
- invoice_number: 发票号
- date: 发票日期
- total_amount: 总金额（数字格式）
- vendor_name: 供应商名称
- customer_name: 客户名称
- items: 发票明细项（如有）
- tax_amount: 税额

只提取实际存在的信息。"""
        },
        "bank_statement": {
            "keywords": ["Statement", "Balance", "Transaction", "Account Statement", "对账单", "余额"],
            "fields": ["account_number", "statement_period", "opening_balance", "closing_balance", "transactions", "total_deposits", "total_withdrawals"],
            "prompt": """分析这份银行对账单，提取以下信息：
- account_number: 账户号码
- statement_period: 对账期间（起始和结束日期）
- opening_balance: 期初余额
- closing_balance: 期末余额
- transactions: 交易明细列表（包含日期、描述、金额）
- total_deposits: 总存入金额
- total_withdrawals: 总支出金额

将交易明细整理为结构化格式。"""
        },
        "receipt": {
            "keywords": ["Receipt", "Payment", "Paid", "收据", "小票"],
            "fields": ["receipt_number", "date", "total_amount", "items", "payment_method", "merchant_name"],
            "prompt": """分析这份收据，提取以下信息：
- receipt_number: 收据号
- date: 日期
- total_amount: 总金额
- items: 商品明细
- payment_method: 支付方式
- merchant_name: 商家名称"""
        },
        "general_image": {
            "keywords": [],
            "fields": ["description", "main_content", "text_found", "objects_detected"],
            "prompt": """描述这张图片的内容：
- description: 图片的整体描述
- main_content: 主要内容概述
- text_found: 图片中发现的所有文字
- objects_detected: 识别到的主要对象或元素

请提供详细的描述。"""
        }
    }

    def __init__(self):
        super().__init__()
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.supported_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.xlsx', '.xls']

    async def extract(
        self,
        content: bytes,
        fields: List[str],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, ExtractionResult]:
        """Extract fields using GPT-4 Vision API with intelligent document type detection"""
        options = options or {}

        try:
            # Prepare the image for API
            base64_image = base64.b64encode(content).decode('utf-8')

            # Check if auto mode is enabled (no fields specified or 'auto' in fields)
            auto_mode = not fields or 'auto' in fields or options.get('auto_detect', False)

            if auto_mode:
                # Detect document type and use appropriate template
                doc_type = await self._detect_document_type(base64_image)
                template = self.DOCUMENT_TEMPLATES.get(doc_type, self.DOCUMENT_TEMPLATES['general_image'])

                # Use template fields and prompt
                fields = template['fields']
                prompt = self._build_smart_extraction_prompt(template, options)

                # Add document type to metadata
                options['detected_document_type'] = doc_type
                self.logger.info(f"Auto-detected document type: {doc_type}")
            else:
                # Use traditional extraction with specified fields
                doc_type = 'manual'  # Set doc_type for manual mode
                prompt = self._build_extraction_prompt(fields, options)

            # Call GPT-4 Vision API
            response = await self._call_vision_api(base64_image, prompt)

            # Parse the response
            extracted_data = self._parse_vision_response(response)

            # Format results
            results = {}
            for field in fields:
                value = extracted_data.get(field)
                results[field] = self.format_result(
                    field_name=field,
                    value=value,
                    method='ai_extraction' if not auto_mode else f'ai_extraction_auto_{doc_type}',
                    error=None if value is not None else f"Field '{field}' not found by AI"
                )

            return results

        except Exception as e:
            self.logger.error(f"Vision API extraction failed: {str(e)}")
            # Return error results for all fields
            results = {}
            for field in fields:
                results[field] = self.format_result(
                    field_name=field,
                    value=None,
                    method='ai_extraction',
                    error=f"Vision API error: {str(e)}"
                )
            return results

    def can_handle(self, file_type: str, content: bytes) -> bool:
        """Check if this adapter can handle the file type"""
        # Vision API can handle most file types
        return any(file_type.endswith(ext) for ext in self.supported_extensions)

    async def _detect_document_type(self, base64_image: str) -> str:
        """Detect document type using Vision API"""
        try:
            detection_prompt = """Please analyze this document image and identify its type. The document may be in any language including Arabic.

Check for these types:
1. iban_document - If it contains IBAN, SWIFT/BIC codes, bank account information (including Arabic: آيبان، سويفت، رقم الحساب)
2. invoice - If it's an invoice or bill
3. bank_statement - If it's a bank statement
4. receipt - If it's a receipt
5. general_image - For other types

Return only the type name, no explanation. Example: iban_document"""

            response = await self._call_vision_api(base64_image, detection_prompt)
            doc_type = response.strip().lower().replace(' ', '_')

            # Validate the detected type
            valid_types = ['iban_document', 'invoice', 'bank_statement', 'receipt', 'general_image']
            if doc_type not in valid_types:
                # Try to match keywords in the response
                response_lower = response.lower()
                if 'iban' in response_lower or 'swift' in response_lower:
                    doc_type = 'iban_document'
                elif 'invoice' in response_lower or '发票' in response_lower:
                    doc_type = 'invoice'
                elif 'statement' in response_lower or '对账单' in response_lower:
                    doc_type = 'bank_statement'
                elif 'receipt' in response_lower or '收据' in response_lower:
                    doc_type = 'receipt'
                else:
                    doc_type = 'general_image'

            self.logger.info(f"Document type detected: {doc_type}")
            return doc_type

        except Exception as e:
            self.logger.warning(f"Document type detection failed: {str(e)}, defaulting to general_image")
            return 'general_image'

    def _build_smart_extraction_prompt(self, template: Dict[str, Any], options: Dict[str, Any]) -> str:
        """Build extraction prompt using document template"""
        base_prompt = template['prompt']

        # Add JSON format instruction
        json_instruction = """

请以JSON格式返回结果。示例格式：
{
    "field1": "value1",
    "field2": 123.45,
    "field3": null
}

重要提示：
1. 只返回JSON，不要其他文字
2. 对于金额字段，使用数字格式（不包含货币符号）
3. 对于日期字段，使用 YYYY-MM-DD 格式
4. 如果字段不存在或不适用，设为 null
5. 对于列表类型字段（如transactions、items），返回数组格式"""

        return base_prompt + json_instruction

    def _build_extraction_prompt(self, fields: List[str], options: Dict[str, Any]) -> str:
        """Build the extraction prompt for GPT-4 Vision"""
        document_hint = options.get('document_hint', 'document')

        prompt = f"""You are a precise document data extraction assistant.
Please analyze this {document_hint} image and extract the following information.

Fields to extract:
{', '.join(fields)}

Instructions:
1. Extract ONLY the requested fields
2. If a field is not found or not applicable, set it as null
3. For dates, use ISO format (YYYY-MM-DD) when possible
4. For amounts/prices, extract numeric values without currency symbols
5. Be precise and extract exact values as they appear

Return the results as a valid JSON object with the field names as keys.
Example format:
{{
    "field1": "value1",
    "field2": 123.45,
    "field3": "2024-01-15",
    "field4": null
}}

IMPORTANT: Return ONLY the JSON object, no additional text or explanation."""

        # Add field-specific hints if provided
        field_hints = options.get('field_hints', {})
        if field_hints:
            hints_text = "\n\nField-specific hints:\n"
            for field, hint in field_hints.items():
                hints_text += f"- {field}: {hint}\n"
            prompt += hints_text

        return prompt

    async def _call_vision_api(self, base64_image: str, prompt: str) -> str:
        """Call OpenAI's GPT-4 Vision API"""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}",
                                    "detail": "high"  # Use high detail for better extraction
                                }
                            }
                        ]
                    }
                ],
                max_tokens=1000,
                temperature=0.1  # Low temperature for more consistent extraction
            )

            # Extract the content from response
            if response.choices and response.choices[0].message:
                return response.choices[0].message.content
            else:
                raise ValueError("Empty response from Vision API")

        except Exception as e:
            self.logger.error(f"Vision API call failed: {str(e)}")
            raise

    def _parse_vision_response(self, response: str) -> Dict[str, Any]:
        """Parse the JSON response from GPT-4 Vision"""
        try:
            # Clean the response - remove markdown code blocks if present
            response = response.strip()
            if response.startswith('```json'):
                response = response[7:]  # Remove ```json
            if response.startswith('```'):
                response = response[3:]  # Remove ```
            if response.endswith('```'):
                response = response[:-3]  # Remove trailing ```

            # Parse JSON
            data = json.loads(response.strip())

            # Validate and clean the data
            cleaned_data = {}
            for key, value in data.items():
                # Convert string "null" to None
                if value == "null" or value == "NULL":
                    value = None
                # Try to convert numeric strings
                elif isinstance(value, str) and key in ['amount', 'total', 'price', 'quantity']:
                    try:
                        # Remove currency symbols and commas
                        clean_value = value.replace('$', '').replace(',', '').strip()
                        if '.' in clean_value:
                            value = float(clean_value)
                        else:
                            value = int(clean_value)
                    except:
                        pass  # Keep as string if conversion fails

                cleaned_data[key] = value

            return cleaned_data

        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse Vision API response as JSON: {e}")
            self.logger.debug(f"Raw response: {response}")

            # Fallback: Try to extract key-value pairs from text
            extracted = {}
            lines = response.split('\n')
            for line in lines:
                if ':' in line:
                    parts = line.split(':', 1)
                    if len(parts) == 2:
                        key = parts[0].strip().lower().replace(' ', '_')
                        value = parts[1].strip()
                        if value.lower() in ['null', 'none', 'n/a']:
                            value = None
                        extracted[key] = value

            return extracted

        except Exception as e:
            self.logger.error(f"Unexpected error parsing Vision response: {e}")
            return {}

    def calculate_confidence(
        self,
        value: Any,
        method: str,
        context: Optional[Dict[str, Any]] = None
    ) -> float:
        """Calculate confidence for Vision API extraction"""
        if value is None:
            return 0.0

        # Base confidence for Vision API
        base_confidence = 0.75

        # Adjust based on value characteristics
        if isinstance(value, str):
            if len(value) < 2:
                base_confidence *= 0.8
            elif len(value) > 200:
                base_confidence *= 0.9  # Long extractions might be less precise

        # Vision API extractions are generally reliable but not perfect
        return min(0.90, base_confidence)