#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查OCR实际输出内容
"""

import os
import json
from invoice_ocr.ocr_engine import OCREngine
from invoice_ocr.pdf_handler import PDFHandler


def main():
    print("=" * 100)
    print("检查OCR实际输出")
    print("=" * 100)
    
    input_dir = os.path.join(os.path.dirname(__file__), 'demo_invoices')
    
    ocr_engine = OCREngine()
    pdf_handler = PDFHandler()
    
    test_files = [
        'invoice_002_scanned_noisy.pdf',
        'invoice_003_scanned_noisy.pdf',
        'invoice_005_scanned_noisy.pdf'
    ]
    
    for pdf_file in test_files:
        pdf_path = os.path.join(input_dir, pdf_file)
        
        print(f"\n{'='*80}")
        print(f"文件: {pdf_file}")
        print(f"{'='*80}")
        
        images = pdf_handler.pdf_to_images(pdf_path)
        
        if images:
            ocr_results = ocr_engine.recognize(images[0])
            
            print(f"\nOCR识别到的所有文本块:")
            for result in ocr_results:
                text = result.get('text', '')
                x = result.get('x', 0)
                y = result.get('y', 0)
                print(f"  [{int(y):4d}, {int(x):4d}] {text}")
            
            print(f"\n查找15-20位的数字/字母组合:")
            for result in ocr_results:
                text = result.get('text', '')
                import re
                matches = re.findall(r'[A-Za-z0-9]{15,20}', text)
                if matches:
                    print(f"  找到: {matches} (原文: {text})")
                    
                    for m in matches:
                        m_upper = m.upper()
                        prefix = m_upper[:2]
                        print(f"    前缀: {prefix}")
                        
                        bank_card_prefixes = ['62', '60', '61', '66', '69', '88', '81', '82', '83', '84', '86', '87', '89', '94', '95', '96', '97', '98', '99', '40', '41', '42', '43', '44', '45', '46', '47', '48', '49', '50', '51', '52', '53', '54', '55', '56', '57', '58', '59', '30', '31', '32', '33', '34', '35', '36', '37', '38', '39']
                        
                        if prefix in bank_card_prefixes:
                            if prefix in ['91', '92', '93']:
                                print(f"    判定: 税号格式 (91/92/93开头)")
                            else:
                                print(f"    判定: 可能是银行卡号 (前缀{prefix}在银行卡列表中)")
                        else:
                            print(f"    判定: 不确定 (前缀{prefix}不在银行卡列表中)")


if __name__ == '__main__':
    main()
