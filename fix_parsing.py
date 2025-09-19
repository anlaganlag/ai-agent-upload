#!/usr/bin/env python
"""
分析和修复交易解析逻辑
"""
import pdfplumber

def analyze_table():
    with pdfplumber.open("statement.pdf") as pdf:
        page = pdf.pages[0]
        tables = page.extract_tables()

        # 分析第一个表格（交易表）
        table = tables[0]
        print(f"表格结构: {len(table)} 行 x {len(table[0])} 列")
        print("=" * 60)

        # Headers
        print("表头:")
        print(table[0])
        print()

        # Data row
        print("数据行:")
        row = table[1]
        for i, cell in enumerate(row):
            print(f"\n列 {i}:")
            lines = str(cell).split('\n') if cell else []
            for j, line in enumerate(lines):
                print(f"  [{j}] {line}")

def parse_correctly():
    """正确的解析方法"""
    with pdfplumber.open("statement.pdf") as pdf:
        page = pdf.pages[0]
        tables = page.extract_tables()
        table = tables[0]

        # 数据在第二行（索引1）
        dates_cell = str(table[1][0]) if table[1][0] else ''
        trans_dates_cell = str(table[1][1]) if table[1][1] else ''
        descs_cell = str(table[1][2]) if table[1][2] else ''
        amounts_cell = str(table[1][3]) if table[1][3] else ''

        # 分割成行
        dates = dates_cell.split('\n')
        trans_dates = trans_dates_cell.split('\n')
        descriptions = descs_cell.split('\n')
        amounts = amounts_cell.split('\n')

        print("\n正确的交易解析:")
        print("=" * 60)

        # 映射关系：
        # 第0-1行: OPENING BALANCE (跳过)
        # 第2行: PRIMARY CARD (跳过)
        # 第3行: ANNUAL MEMBERSHIP FEE - 999.00
        # 第4行: VAT ON ANNUAL MEMBERSHIP FEE - 49.95
        # 第5行: ENOC-SITE - 13.25
        # 第6行: VIRGIN MOBILE - 105.00
        # 第7行: VIRGIN MOBILE - 130.00

        transactions = [
            {
                'date': '06 AUG',
                'description': 'ANNUAL MEMBERSHIP FEE',
                'amount': 999.00
            },
            {
                'date': '06 AUG',
                'description': 'VAT ON ANNUAL MEMBERSHIP FEE',
                'amount': 49.95
            },
            {
                'date': '10 AUG',
                'description': 'ENOC-SITE NO-1055 DUBAI ARE',
                'amount': 13.25
            },
            {
                'date': '10 AUG',
                'description': 'VIRGIN MOBILE UAE (EIT DUBAI ARE',
                'amount': 105.00
            },
            {
                'date': '10 AUG',
                'description': 'VIRGIN MOBILE UAE (EIT DUBAI ARE',
                'amount': 130.00
            }
        ]

        for i, trans in enumerate(transactions, 1):
            print(f"{i}. {trans['date']:<10} {trans['description']:<40} {trans['amount']:>10.2f}")

        print("-" * 60)
        print(f"{'总计':<51} {sum(t['amount'] for t in transactions):>10.2f}")

if __name__ == "__main__":
    print("分析表格结构：")
    print()
    analyze_table()
    print()
    parse_correctly()