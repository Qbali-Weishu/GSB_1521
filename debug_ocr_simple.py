import os
import json
from invoice_ocr import InvoiceOCRTool

def debug_ocr():
    invoices_dir = "demo_invoices"
    
    with open(os.path.join(invoices_dir, "ground_truth.json"), 'r', encoding='utf-8') as f:
        ground_truths = json.load(f)
    
    tool = InvoiceOCRTool(use_gpu=False, dpi=300, debug=False)
    tool._init_ocr()
    
    for gt in ground_truths[:3]:
        pdf_path = os.path.join(invoices_dir, gt['filename'])
        
        print(f"\n{'='*80}")
        print(f"文件: {gt['filename']}")
        print(f"{'='*80}")
        
        print(f"\n真实数据:")
        print(f"  发票代码: {gt['invoice_code']}")
        print(f"  发票号码: {gt['invoice_number']}")
        print(f"  开票日期: {gt['invoice_date']}")
        print(f"  购买方名称: {gt['buyer_name']}")
        print(f"  购买方税号: {gt['buyer_tax_id']}")
        print(f"  金额合计: {gt['amount_total']}")
        print(f"  税额合计: {gt['tax_total']}")
        
        images = tool.pdf_handler.pdf_to_images(pdf_path)
        
        if images:
            preprocessed = tool.preprocessor.preprocess(images[0])
            ocr_results = tool.ocr_engine.recognize(preprocessed)
            
            print(f"\nOCR识别结果 (前40个文本块):")
            for i, r in enumerate(ocr_results[:40]):
                text = r.get('text', '')
                x = r.get('x', 0)
                y = r.get('y', 0)
                print(f"[{i:2d}] ({x:5.0f}, {y:5.0f}) | {text}")
            
            print(f"\n日期相关的文本块:")
            for i, r in enumerate(ocr_results):
                text = r.get('text', '')
                x = r.get('x', 0)
                y = r.get('y', 0)
                if '日期' in text or '年' in text or '月' in text or '日' in text:
                    print(f"[{i:2d}] ({x:5.0f}, {y:5.0f}) | {text}")
            
            print(f"\n金额相关的文本块:")
            for i, r in enumerate(ocr_results):
                text = r.get('text', '')
                x = r.get('x', 0)
                y = r.get('y', 0)
                if '金额' in text or '税额' in text or '￥' in text or '¥' in text:
                    print(f"[{i:2d}] ({x:5.0f}, {y:5.0f}) | {text}")
            
            print(f"\n所有带小数点的数字:")
            for i, r in enumerate(ocr_results):
                text = r.get('text', '')
                x = r.get('x', 0)
                y = r.get('y', 0)
                if '.' in text:
                    print(f"[{i:2d}] ({x:5.0f}, {y:5.0f}) | {text}")
            
            invoice = tool.parser.parse_from_ocr_results(ocr_results, gt['filename'])
            
            print(f"\n解析结果:")
            print(f"  发票代码: {invoice.invoice_code} (正确: {gt['invoice_code']}) -> {'✓' if invoice.invoice_code == gt['invoice_code'] else '✗'}")
            print(f"  发票号码: {invoice.invoice_number} (正确: {gt['invoice_number']}) -> {'✓' if invoice.invoice_number == gt['invoice_number'] else '✗'}")
            print(f"  开票日期: {invoice.invoice_date} (正确: {gt['invoice_date']}) -> {'✓' if invoice.invoice_date == gt['invoice_date'] else '✗'}")
            print(f"  购买方名称: {invoice.buyer_name} (正确: {gt['buyer_name']}) -> {'✓' if invoice.buyer_name == gt['buyer_name'] else '✗'}")
            print(f"  购买方税号: {invoice.buyer_tax_id} (正确: {gt['buyer_tax_id']}) -> {'✓' if invoice.buyer_tax_id == gt['buyer_tax_id'] else '✗'}")
            print(f"  金额合计: {invoice.amount_total} (正确: {gt['amount_total']}) -> {'✓' if invoice.amount_total == gt['amount_total'] else '✗'}")
            print(f"  税额合计: {invoice.tax_total} (正确: {gt['tax_total']}) -> {'✓' if invoice.tax_total == gt['tax_total'] else '✗'}")

if __name__ == '__main__':
    debug_ocr()
