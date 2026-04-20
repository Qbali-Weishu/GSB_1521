#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查电子发票的文本内容
"""

import os
from invoice_ocr.pdf_handler import PDFHandler


def main():
    print("=" * 100)
    print("检查电子发票的文本内容")
    print("=" * 100)
    
    input_dir = os.path.join(os.path.dirname(__file__), 'demo_invoices')
    
    pdf_handler = PDFHandler()
    
    test_files = [
        'invoice_001_electronic.pdf',
        'invoice_002_electronic.pdf',
        'invoice_003_electronic.pdf',
    ]
    
    for pdf_file in test_files:
        pdf_path = os.path.join(input_dir, pdf_file)
        
        print(f"\n{'='*80}")
        print(f"文件: {pdf_file}")
        print(f"{'='*80}")
        
        is_text = pdf_handler.is_text_pdf(pdf_path)
        print(f"是否是文本PDF: {is_text}")
        
        text = pdf_handler.extract_text_directly(pdf_path)
        if text:
            print(f"\n文本内容:")
            print("-" * 80)
            print(text)
            print("-" * 80)
        
        text_blocks = pdf_handler.extract_text_with_positions(pdf_path)
        if text_blocks:
            print(f"\n带位置的文本块 ({len(text_blocks)} 个):")
            print("-" * 80)
            for block in text_blocks:
                print(f"  [{int(block.get('y', 0)):4d}, {int(block.get('x', 0)):4d}] {block.get('text', '')}")
            print("-" * 80)


if __name__ == '__main__':
    main()
