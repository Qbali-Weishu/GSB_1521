import os
import json
from invoice_ocr import InvoiceOCRTool

def debug_amounts():
    invoices_dir = "demo_invoices"
    
    with open(os.path.join(invoices_dir, "ground_truth.json"), 'r', encoding='utf-8') as f:
        ground_truths = json.load(f)
    
    tool = InvoiceOCRTool(use_gpu=False, dpi=300, debug=False)
    tool._init_ocr()
    
    print("=" * 100)
    print("金额识别详细分析")
    print("=" * 100)
    
    correct_amount = 0
    correct_tax = 0
    total = 0
    
    for gt in ground_truths:
        pdf_path = os.path.join(invoices_dir, gt['filename'])
        
        images = tool.pdf_handler.pdf_to_images(pdf_path)
        
        if images:
            preprocessed = tool.preprocessor.preprocess(images[0])
            ocr_results = tool.ocr_engine.recognize(preprocessed)
            invoice = tool.parser.parse_from_ocr_results(ocr_results, gt['filename'])
            
            expected_amount = gt['amount_total']
            expected_tax = gt['tax_total']
            expected_total = expected_amount + expected_tax
            
            rec_amount = invoice.amount_total
            rec_tax = invoice.tax_total
            
            amount_correct = False
            tax_correct = False
            
            if rec_amount is not None and expected_amount is not None:
                if abs(float(rec_amount) - float(expected_amount)) < 0.1:
                    amount_correct = True
                    correct_amount += 1
            
            if rec_tax is not None and expected_tax is not None:
                if abs(float(rec_tax) - float(expected_tax)) < 0.1:
                    tax_correct = True
                    correct_tax += 1
            
            total += 1
            
            amount_status = "✓" if amount_correct else "✗"
            tax_status = "✓" if tax_correct else "✗"
            
            if not amount_correct or not tax_correct:
                print(f"\n{gt['filename']} ({gt['type']})")
                print(f"  真实数据: 金额={expected_amount}, 税额={expected_tax}, 价税合计={expected_total:.2f}")
                print(f"  识别结果: 金额={rec_amount}, 税额={rec_tax}")
                print(f"  状态: 金额{amount_status}, 税额{tax_status}")
                
                if rec_amount is not None and expected_amount is not None:
                    diff = abs(float(rec_amount) - float(expected_amount))
                    if diff > 0.01:
                        print(f"  金额差异: {diff}")
                
                all_amounts = []
                for block in ocr_results:
                    text = block.get('text', '')
                    y = block.get('y', 0)
                    
                    if '金额' in text or '税额' in text or '价税' in text or '￥' in text or '¥' in text or '.' in text:
                        import re
                        amt_match = re.search(r'[\d,]+\.\d{1,2}', text)
                        if amt_match:
                            try:
                                amt = float(re.sub(r'[,，]', '', amt_match.group(0)))
                                all_amounts.append((text, amt, y))
                            except:
                                pass
                
                if all_amounts:
                    print(f"  OCR识别到的金额相关文本:")
                    for text, amt, y in sorted(all_amounts, key=lambda x: x[2]):
                        kw = []
                        if '金额' in text: kw.append('金额')
                        if '税额' in text: kw.append('税额')
                        if '价税' in text: kw.append('价税')
                        kw_str = f" ({','.join(kw)})" if kw else ""
                        print(f"    y={y:4.0f}: {text} -> {amt}{kw_str}")
    
    print("\n" + "=" * 100)
    print(f"汇总: 金额正确率={correct_amount}/{total} ({correct_amount/total*100:.1f}%), 税额正确率={correct_tax}/{total} ({correct_tax/total*100:.1f}%)")
    print("=" * 100)

if __name__ == '__main__':
    debug_amounts()
