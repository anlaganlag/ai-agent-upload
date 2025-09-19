#!/usr/bin/env python
"""
测试UI准备情况 - 验证银行对账单提取
"""
import asyncio
import httpx
import json

async def test():
    """测试银行对账单提取"""

    print("🏦 测试银行对账单提取功能")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=60.0) as client:
        with open("statement.pdf", 'rb') as f:
            files = {'file': ("statement.pdf", f, 'application/pdf')}

            print("📤 上传文件: statement.pdf")
            print("🔍 使用自动检测模式...")

            response = await client.post(
                "http://localhost:8000/extract/auto",
                files=files
            )

            if response.status_code == 200:
                data = response.json()

                print(f"\n✅ 处理成功: {data['success']}")

                # 检查是否检测为银行对账单
                fields = data.get('fields', {})

                if 'transactions' in fields:
                    print("\n✅ 正确识别为银行对账单！")

                    transactions = fields['transactions'].get('value', [])
                    if transactions:
                        print(f"\n💳 提取到 {len(transactions)} 笔交易：")
                        print("-" * 50)

                        total = 0
                        for i, trans in enumerate(transactions, 1):
                            amount = float(trans.get('amount', 0))
                            desc = trans.get('description', '')
                            date = trans.get('post_date', trans.get('date', ''))

                            print(f"{i}. {date:<10} {desc[:40]:<40} {amount:>10.2f}")
                            total += amount

                        print("-" * 50)
                        print(f"{'总计':<51} {total:>10.2f}")
                    else:
                        print("⚠️ 未提取到交易明细")

                else:
                    print("\n❌ 错误：未识别为银行对账单")
                    print("检测到的字段：", list(fields.keys()))

                    # 检查是否被误识别为其他类型
                    if 'invoice_number' in fields:
                        print("⚠️ 被误识别为发票！")

                # 保存完整结果
                with open('test_result.json', 'w', encoding='utf-8') as out:
                    json.dump(data, out, indent=2, ensure_ascii=False)
                print(f"\n💾 完整结果保存至 test_result.json")

            else:
                print(f"❌ 错误: {response.status_code}")
                print(response.text)

if __name__ == "__main__":
    print("请确保服务器正在运行: python -m uvicorn api.main:app --reload")
    print()
    asyncio.run(test())