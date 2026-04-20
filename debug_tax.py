#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试税额识别问题
"""

import os
import json
from typing import List, Dict
from invoice_ocr.invoice_ocr_tool import InvoiceOCRTool
from generate_demo_invoices import InvoiceData


def load_ground_truth() -> List[Dict]:
    """
    从 JSON 文件加载真实数据
    """
    json_path = os.path.join(os.path.dirname(__file__), 'demo_invoices', 'ground_truth.json')
    if os.path.exists(json_path):
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def main():
    """
    主函数
    """
    print("=" * 100)
    print("税额识别详细分析")
    print("=" * 100)
    
    input_dir = os.path.join(os.path.dirname(__file__), 'demo_invoices')
    
    ground_truth = load_ground_truth()
    
    tool = InvoiceOCRTool()
    
    pdf_files = sorted([f for f in os.listdir(input_dir) if f.endswith('.pdf')])
    
    correct_amount = 0
    correct_tax = 0
    total = 0
    
    for pdf_file in pdf_files:
        pdf_path = os.path.join(input_dir, pdf_file)
        
        truth = None
        for t in ground_truth:
            if t.get('filename') == pdf_file:
                truth = t
                break
        
        if truth is None:
            continue
        
        total += 1
        
        invoice = tool.process_single_file(pdf_path)
        
        if not invoice:
            print(f"\n{pdf_file}: 识别失败")
            continue
        
        real_amount = float(truth.get('amount_total', 0))
        real_tax = float(truth.get('tax_total', 0))
        real_total = real_amount + real_tax
        
        identified_amount = invoice.amount_total if invoice.amount_total else 0.0
        identified_tax = invoice.tax_total if invoice.tax_total else 0.0
        
        amount_ok = abs(identified_amount - real_amount) < 0.1
        tax_ok = abs(identified_tax - real_tax) < 0.1
        
        if amount_ok:
            correct_amount += 1
        if tax_ok:
            correct_tax += 1
        
        invoice_type = truth.get('type', 'unknown')
        
        print(f"\n{pdf_file} ({invoice_type})")
        print(f"  真实数据: 金额={real_amount}, 税额={real_tax}, 价税合计={real_total}")
        print(f"  识别结果: 金额={identified_amount}, 税额={identified_tax}")
        print(f"  状态: 金额{'✓' if amount_ok else '✗'}, 税额{'✓' if tax_ok else '✗'}")
        
        if not tax_ok:
            print(f"  税额差异: {abs(identified_tax - real_tax)}")
    
    print("\n" + "=" * 100)
    print(f"汇总: 金额正确率={correct_amount}/{total} ({correct_amount/total*100:.1f}%), 税额正确率={correct_tax}/{total} ({correct_tax/total*100:.1f}%)")
    print("=" * 100)


if __name__ == '__main__':
    main()
