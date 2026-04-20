#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
详细调试电子发票的税额识别问题
"""

import os
import json
from invoice_ocr.invoice_ocr_tool import InvoiceOCRTool
from invoice_ocr.pdf_handler import PDFHandler


def load_ground_truth() -> list:
    json_path = os.path.join(os.path.dirname(__file__), 'demo_invoices', 'ground_truth.json')
    if os.path.exists(json_path):
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def main():
    print("=" * 100)
    print("详细调试电子发票的税额识别问题")
    print("=" * 100)
    
    input_dir = os.path.join(os.path.dirname(__file__), 'demo_invoices')
    
    ground_truth = load_ground_truth()
    
    pdf_handler = PDFHandler()
    tool = InvoiceOCRTool()
    
    electronic_invoices = [t for t in ground_truth if t.get('type') == 'electronic']
    
    print(f"\n共找到 {len(electronic_invoices)} 张电子发票")
    
    for truth in electronic_invoices:
        filename = truth.get('filename', '')
        pdf_path = os.path.join(input_dir, filename)
        
        print(f"\n{'='*80}")
        print(f"文件: {filename}")
        print(f"{'='*80}")
        
        print(f"真实数据:")
        print(f"  金额合计: {truth.get('amount_total')}")
        print(f"  税额合计: {truth.get('tax_total')}")
        print(f"  价税合计: {truth.get('amount_total', 0) + truth.get('tax_total', 0)}")
        
        text = pdf_handler.extract_text_directly(pdf_path)
        if text:
            print(f"\nPDF文本内容:")
            print("-" * 80)
            print(text)
            print("-" * 80)
        
        print(f"\n解析器识别结果:")
        invoice = tool.process_single_file(pdf_path)
        if invoice:
            print(f"  金额合计: {invoice.amount_total}")
            print(f"  税额合计: {invoice.tax_total}")
            print(f"  置信度: {invoice.confidence:.2f}")
            
            amount_ok = invoice.amount_total is not None and abs(invoice.amount_total - truth.get('amount_total', 0)) < 0.1
            tax_ok = invoice.tax_total is not None and abs(invoice.tax_total - truth.get('tax_total', 0)) < 0.1
            
            print(f"\n  状态: 金额{'✓' if amount_ok else '✗'}, 税额{'✓' if tax_ok else '✗'}")
            
            if not tax_ok:
                print(f"  税额差异: 识别={invoice.tax_total}, 期望={truth.get('tax_total')}")


if __name__ == '__main__':
    main()
