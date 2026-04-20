import os
import json
from invoice_ocr import InvoiceOCRTool

def debug_single_file(pdf_path, ground_truth):
    tool = InvoiceOCRTool(use_gpu=False, dpi=300, debug=False)
    
    print(f"\n{'='*60}")
    print(f"文件: {os.path.basename(pdf_path)}")
    print(f"{'='*60}")
    
    print("\n--- 真实数据 ---")
    print(json.dumps(ground_truth, ensure_ascii=False, indent=2))
    
    text_pdf, images = tool.pdf_handler.process_pdf(pdf_path)
    
    print(f"\n--- PDF类型 ---")
    print(f"文本PDF: {text_pdf}")
    print(f"图像数量: {len(images)}")
    
    if images:
        preprocessed = tool.preprocessor.preprocess(images[0])
        
        if tool.ocr_engine is None:
            tool.ocr_engine = tool._get_ocr_engine()
        
        ocr_results = tool.ocr_engine.recognize(preprocessed)
        
        print(f"\n--- OCR识别结果 ({len(ocr_results)} 个文本块) ---")
        for i, r in enumerate(ocr_results[:30]):
            text = r.get('text', '')
            x = r.get('x', 0)
            y = r.get('y', 0)
            print(f"[{i:2d}] ({x:4d}, {y:4d}) | {text}")
        
        print(f"\n--- 解析结果 ---")
        invoice = tool.parser.parse_from_ocr_results(ocr_results, os.path.basename(pdf_path))
        print(f"发票代码: {invoice.invoice_code}")
        print(f"发票号码: {invoice.invoice_number}")
        print(f"开票日期: {invoice.invoice_date}")
        print(f"购买方名称: {invoice.buyer_name}")
        print(f"购买方税号: {invoice.buyer_tax_id}")
        print(f"金额合计: {invoice.amount_total}")
        print(f"税额合计: {invoice.tax_total}")

def main():
    invoices_dir = "demo_invoices"
    
    with open(os.path.join(invoices_dir, "ground_truth.json"), 'r', encoding='utf-8') as f:
        ground_truths = json.load(f)
    
    for gt in ground_truths[:2]:
        pdf_path = os.path.join(invoices_dir, gt['filename'])
        debug_single_file(pdf_path, gt)

if __name__ == '__main__':
    main()
