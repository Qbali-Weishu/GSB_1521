#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查特定发票的OCR输出
"""

import os
from invoice_ocr.ocr_engine import OCREngine
from invoice_ocr.pdf_handler import PDFHandler
from invoice_ocr.image_preprocessor import ImagePreprocessor


def main():
    print("=" * 100)
    print("检查 invoice_004_scanned_noisy.pdf 的OCR输出")
    print("=" * 100)
    
    input_dir = os.path.join(os.path.dirname(__file__), 'demo_invoices')
    pdf_file = 'invoice_004_scanned_noisy.pdf'
    pdf_path = os.path.join(input_dir, pdf_file)
    
    ocr_engine = OCREngine()
    pdf_handler = PDFHandler()
    preprocessor = ImagePreprocessor(debug=False)
    
    images = pdf_handler.pdf_to_images(pdf_path)
    
    if images:
        print(f"\n原始图片尺寸: {images[0].shape}")
        
        preprocessed = preprocessor.preprocess(images[0])
        print(f"预处理后图片尺寸: {preprocessed.shape}")
        
        print(f"\n{'='*80}")
        print("原始图片的OCR输出:")
        print(f"{'='*80}")
        ocr_results_original = ocr_engine.recognize(images[0])
        for result in ocr_results_original:
            text = result.get('text', '')
            x = int(result.get('x', 0))
            y = int(result.get('y', 0))
            print(f"  [{y:4d}, {x:4d}] {text}")
        
        print(f"\n{'='*80}")
        print("预处理后图片的OCR输出:")
        print(f"{'='*80}")
        ocr_results_preprocessed = ocr_engine.recognize(preprocessed)
        for result in ocr_results_preprocessed:
            text = result.get('text', '')
            x = int(result.get('x', 0))
            y = int(result.get('y', 0))
            print(f"  [{y:4d}, {x:4d}] {text}")


if __name__ == '__main__':
    main()
