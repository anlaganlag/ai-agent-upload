import asyncio
import httpx

API_URL = "http://localhost:8000"

async def test():
    async with httpx.AsyncClient(timeout=30.0) as client:
        with open("Bank_IBAN_Letter_Arabic.pdf", 'rb') as f:
            files = {'file': ("Bank_IBAN_Letter_Arabic.pdf", f, 'application/pdf')}

            response = await client.post(
                f"{API_URL}/extract/auto",
                files=files
            )

            print(f"Status: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                print(f"Success: {result['success']}")

                if result['success']:
                    print("\n✅ Extracted Fields:")
                    for field, data in result['fields'].items():
                        if data['value']:
                            print(f"  • {field}: {data['value']}")
                else:
                    print("\n❌ Extraction failed")
                    if result.get('errors'):
                        for error in result['errors']:
                            print(f"  - {error}")
            else:
                print(f"Error: {response.text}")

asyncio.run(test())