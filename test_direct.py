import asyncio
from core.processor import DocumentProcessor

async def test():
    processor = DocumentProcessor()

    with open("Bank_IBAN_Letter_English.pdf", "rb") as f:
        content = f.read()

    print("Testing with fields=['auto']")
    result = await processor.extract(
        file_content=content,
        filename="Bank_IBAN_Letter_English.pdf",
        fields=['auto'],
        processing_level='auto',
        options={'auto_detect': True}
    )

    print(f"Success: {result.success}")
    print(f"Fields in result: {list(result.fields.keys())}")
    print(f"Methods used: {result.metadata.get('methods_used')}")

    for field_name, field_data in result.fields.items():
        print(f"  {field_name}: {field_data.get('value')}")

asyncio.run(test())