"""
Image Intent Recognition and Product Recommendation Adapter
图片意图识别和产品推荐适配器
"""
import base64
import logging
from typing import Dict, Any, Optional
from openai import AsyncOpenAI
from config.settings import settings


class ImageIntentAdapter:
    """Simple image recognition and product recommendation"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model

        # Product recommendation templates in multiple languages
        self.RECOMMENDATIONS = {
            "house": {
                "en": "I see you're interested in real estate. Would you like to learn about our mortgage options?",
                "zh": "看到您对房产感兴趣，需要了解我们的房贷方案吗？",
                "ar": "أرى أنك مهتم بالعقارات. هل تود التعرف على خيارات الرهن العقاري لدينا؟"
            },
            "luxury_car": {
                "en": "Nice car! Are you interested in our auto loan services with competitive rates?",
                "zh": "看到您关注豪车！需要了解我们优惠的汽车贷款服务吗？",
                "ar": "سيارة رائعة! هل أنت مهتم بخدمات قروض السيارات لدينا؟"
            },
            "car": {
                "en": "Looking for a vehicle? Check out our auto financing options.",
                "zh": "看到您在看车，需要了解汽车金融方案吗？",
                "ar": "تبحث عن سيارة؟ تعرف على خيارات تمويل السيارات لدينا."
            },
            "credit_card": {
                "en": "Need a new credit card? We have various rewards programs available.",
                "zh": "需要办理新的信用卡吗？我们有多种优惠和返现计划。",
                "ar": "هل تحتاج بطاقة ائتمان جديدة؟ لدينا برامج مكافآت متنوعة."
            },
            "jewelry": {
                "en": "Beautiful jewelry! Need insurance or financing for luxury items?",
                "zh": "精美的珠宝！需要了解贵重物品保险或消费贷款吗？",
                "ar": "مجوهرات جميلة! هل تحتاج تأمين أو تمويل للأشياء الثمينة؟"
            },
            "travel": {
                "en": "Planning a trip? Our travel credit cards offer great rewards and no foreign fees.",
                "zh": "计划旅行？我们的旅游信用卡提供丰厚积分和免境外手续费。",
                "ar": "تخطط لرحلة؟ بطاقاتنا الائتمانية للسفر تقدم مكافآت رائعة."
            },
            "electronics": {
                "en": "New gadget? We offer 0% installment plans for electronics.",
                "zh": "新的电子产品？我们提供0利率分期付款计划。",
                "ar": "جهاز جديد؟ نقدم خطط أقساط بدون فوائد للإلكترونيات."
            },
            "vacation": {
                "en": "Vacation time? Consider our travel loans or vacation savings accounts.",
                "zh": "度假时光？了解我们的旅游贷款或假期储蓄账户。",
                "ar": "وقت الإجازة؟ فكر في قروض السفر أو حسابات توفير العطلات."
            },
            "shopping": {
                "en": "Shopping? Get cashback with our rewards credit cards.",
                "zh": "购物？使用我们的返现信用卡获得现金回馈。",
                "ar": "تسوق؟ احصل على استرداد نقدي مع بطاقاتنا الائتمانية."
            },
            "bank_statement": {
                "en": "Reviewing your finances? Try our budgeting tools and savings accounts.",
                "zh": "查看财务状况？试试我们的预算工具和储蓄账户。",
                "ar": "مراجعة أموالك؟ جرب أدوات الميزانية وحسابات التوفير."
            },
            "investment": {
                "en": "Interested in investing? Explore our investment products and advisory services.",
                "zh": "对投资感兴趣？探索我们的投资产品和咨询服务。",
                "ar": "مهتم بالاستثمار؟ اكتشف منتجاتنا الاستثمارية."
            },
            "other": {
                "en": "How can we help you today? We offer various financial services.",
                "zh": "有什么可以帮助您的？我们提供多种金融服务。",
                "ar": "كيف يمكننا مساعدتك اليوم؟ نقدم خدمات مالية متنوعة."
            }
        }

    async def recognize_and_recommend(
        self,
        image_content: bytes,
        language: str = "en"
    ) -> Dict[str, Any]:
        """
        Recognize image content and provide product recommendations

        Args:
            image_content: Image bytes
            language: Language for recommendation (en, zh, ar)

        Returns:
            Dictionary with category, recommendation, and confidence
        """
        try:
            # Encode image to base64
            base64_image = base64.b64encode(image_content).decode('utf-8')

            # Build recognition prompt
            prompt = """Analyze this image and identify the main subject.
Return ONLY ONE of these categories:

- house (if it shows a house, building, or real estate)
- luxury_car (if it shows an expensive/luxury car like BMW, Mercedes, Ferrari)
- car (if it shows a regular car)
- credit_card (if it shows a credit card or debit card)
- jewelry (if it shows jewelry, watches, or luxury accessories)
- travel (if it shows vacation destinations, beaches, landmarks)
- electronics (if it shows phones, computers, gadgets)
- vacation (if it shows people on vacation or holiday scenes)
- shopping (if it shows shopping malls, stores, or shopping bags)
- bank_statement (if it shows bank statements or financial documents)
- investment (if it shows stocks, charts, or investment related)
- other (if none of the above)

Return only the category name, nothing else. Example: house"""

            # Call Vision API
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}",
                                    "detail": "low"  # Use low detail for faster response
                                }
                            }
                        ]
                    }
                ],
                max_tokens=50,
                temperature=0.1
            )

            # Extract category from response
            category = response.choices[0].message.content.strip().lower()

            # Validate category
            if category not in self.RECOMMENDATIONS:
                category = "other"

            # Get recommendation in specified language
            recommendation = self.RECOMMENDATIONS[category].get(
                language,
                self.RECOMMENDATIONS[category]["en"]  # Fallback to English
            )

            # Build response
            result = {
                "success": True,
                "category": category,
                "recommendation": recommendation,
                "confidence": 0.85,
                "language": language,
                "products": self._get_related_products(category)
            }

            self.logger.info(f"Image recognized as: {category}")
            return result

        except Exception as e:
            self.logger.error(f"Image recognition failed: {str(e)}")
            return {
                "success": False,
                "category": "other",
                "recommendation": self.RECOMMENDATIONS["other"].get(language, "How can we help you today?"),
                "confidence": 0.0,
                "error": str(e)
            }

    def _get_related_products(self, category: str) -> list:
        """Get related financial products based on category"""

        product_mapping = {
            "house": ["Mortgage Loan", "Home Insurance", "Property Investment"],
            "luxury_car": ["Premium Auto Loan", "Luxury Vehicle Insurance", "Private Banking"],
            "car": ["Auto Loan", "Vehicle Insurance", "Car Savings Plan"],
            "credit_card": ["Cashback Card", "Travel Card", "Premium Card"],
            "jewelry": ["Valuable Items Insurance", "Personal Loan", "Safety Deposit Box"],
            "travel": ["Travel Card", "Travel Insurance", "Foreign Currency"],
            "electronics": ["0% Installment Plan", "Purchase Protection", "Extended Warranty"],
            "vacation": ["Travel Loan", "Vacation Savings", "Travel Insurance"],
            "shopping": ["Cashback Card", "Shopping Loan", "Rewards Program"],
            "bank_statement": ["Savings Account", "Budget Planner", "Financial Advisory"],
            "investment": ["Investment Account", "Mutual Funds", "Wealth Management"],
            "other": ["Personal Banking", "Credit Card", "Savings Account"]
        }

        return product_mapping.get(category, product_mapping["other"])

    async def analyze_batch(self, images: list, language: str = "en") -> list:
        """Analyze multiple images and provide recommendations"""
        results = []
        for image in images:
            result = await self.recognize_and_recommend(image, language)
            results.append(result)
        return results