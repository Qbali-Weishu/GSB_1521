#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
详细调试脚本：查看每个字段的识别情况
"""

import os
import json
from typing import List, Dict
from invoice_ocr.invoice_ocr_tool import InvoiceOCRTool


def load_ground_truth() -> List[Dict]:
    json_path = os.path.join(os.path.dirname(__file__), 'demo_invoices', 'ground_truth.json')
    if os.path.exists(json_path):
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def main():
    print("=" * 100)
    print("详细字段识别分析")
    print("=" * 100)
    
    input_dir = os.path.join(os.path.dirname(__file__), 'demo_invoices')
    
    ground_truth = load_ground_truth()
    
    tool = InvoiceOCRTool()
    
    pdf_files = sorted([f for f in os.listdir(input_dir) if f.endswith('.pdf')])
    
    field_stats = {
        'invoice_code': {'correct': 0, 'total': 0, 'errors': []},
        'invoice_number': {'correct': 0, 'total': 0, 'errors': []},
        'invoice_date': {'correct': 0, 'total': 0, 'errors': []},
        'buyer_name': {'correct': 0, 'total': 0, 'errors': []},
        'buyer_tax_id': {'correct': 0, 'total': 0, 'errors': []},
        'amount_total': {'correct': 0, 'total': 0, 'errors': []},
        'tax_total': {'correct': 0, 'total': 0, 'errors': []},
    }
    
    field_names = {
        'invoice_code': '发票代码',
        'invoice_number': '发票号码',
        'invoice_date': '开票日期',
        'buyer_name': '购买方名称',
        'buyer_tax_id': '购买方税号',
        'amount_total': '金额合计',
        'tax_total': '税额合计',
    }
    
    for pdf_file in pdf_files:
        pdf_path = os.path.join(input_dir, pdf_file)
        
        truth = None
        for t in ground_truth:
            if t.get('filename') == pdf_file:
                truth = t
                break
        
        if truth is None:
            continue
        
        invoice = tool.process_single_file(pdf_path)
        
        if not invoice:
            print(f"\n{pdf_file}: 识别失败")
            continue
        
        invoice_type = truth.get('type', 'unknown')
        
        comparisons = {
            'invoice_code': (str(getattr(invoice, 'invoice_code', '') or '').strip(), str(truth.get('invoice_code', '') or '').strip()),
            'invoice_number': (str(getattr(invoice, 'invoice_number', '') or '').strip(), str(truth.get('invoice_number', '') or '').strip()),
            'invoice_date': (str(getattr(invoice, 'invoice_date', '') or '').strip(), str(truth.get('invoice_date', '') or '').strip()),
            'buyer_name': (str(getattr(invoice, 'buyer_name', '') or '').strip(), str(truth.get('buyer_name', '') or '').strip()),
            'buyer_tax_id': (str(getattr(invoice, 'buyer_tax_id', '') or '').strip(), str(truth.get('buyer_tax_id', '') or '').strip()),
        }
        
        amount_recognized = getattr(invoice, 'amount_total', None)
        amount_truth = truth.get('amount_total', 0)
        tax_recognized = getattr(invoice, 'tax_total', None)
        tax_truth = truth.get('tax_total', 0)
        
        has_error = False
        
        for field, (recognized, expected) in comparisons.items():
            field_stats[field]['total'] += 1
            if recognized == expected:
                field_stats[field]['correct'] += 1
            else:
                field_stats[field]['errors'].append({
                    'file': pdf_file,
                    'type': invoice_type,
                    'recognized': recognized,
                    'expected': expected
                })
                has_error = True
        
        field_stats['amount_total']['total'] += 1
        if amount_recognized is not None and abs(amount_recognized - amount_truth) < 0.1:
            field_stats['amount_total']['correct'] += 1
        else:
            field_stats['amount_total']['errors'].append({
                'file': pdf_file,
                'type': invoice_type,
                'recognized': amount_recognized,
                'expected': amount_truth
            })
            has_error = True
        
        field_stats['tax_total']['total'] += 1
        if tax_recognized is not None and abs(tax_recognized - tax_truth) < 0.1:
            field_stats['tax_total']['correct'] += 1
        else:
            field_stats['tax_total']['errors'].append({
                'file': pdf_file,
                'type': invoice_type,
                'recognized': tax_recognized,
                'expected': tax_truth
            })
            has_error = True
        
        if has_error:
            print(f"\n{pdf_file} ({invoice_type})")
            print(f"  真实数据:")
            print(f"    发票代码: {truth.get('invoice_code')}")
            print(f"    发票号码: {truth.get('invoice_number')}")
            print(f"    开票日期: {truth.get('invoice_date')}")
            print(f"    购买方名称: {truth.get('buyer_name')}")
            print(f"    购买方税号: {truth.get('buyer_tax_id')}")
            print(f"    金额合计: {truth.get('amount_total')}")
            print(f"    税额合计: {truth.get('tax_total')}")
            print(f"  识别结果:")
            print(f"    发票代码: {invoice.invoice_code}")
            print(f"    发票号码: {invoice.invoice_number}")
            print(f"    开票日期: {invoice.invoice_date}")
            print(f"    购买方名称: {invoice.buyer_name}")
            print(f"    购买方税号: {invoice.buyer_tax_id}")
            print(f"    金额合计: {invoice.amount_total}")
            print(f"    税额合计: {invoice.tax_total}")
    
    print("\n" + "=" * 100)
    print("各字段错误详情")
    print("=" * 100)
    
    for field, stats in field_stats.items():
        if stats['errors']:
            print(f"\n{field_names[field]} ({stats['correct']}/{stats['total']} = {stats['correct']/stats['total']*100:.2f}%):")
            for err in stats['errors']:
                print(f"  - {err['file']} ({err['type']}): 识别=[{err['recognized']}], 期望=[{err['expected']}]")
    
    print("\n" + "=" * 100)
    print("汇总统计")
    print("=" * 100)
    
    total_correct = 0
    total_fields = 0
    for field, stats in field_stats.items():
        total_correct += stats['correct']
        total_fields += stats['total']
        acc = stats['correct'] / stats['total'] * 100 if stats['total'] > 0 else 0
        print(f"{field_names[field]}: {stats['correct']}/{stats['total']} ({acc:.2f}%)")
    
    print(f"\n整体准确率: {total_correct}/{total_fields} = {total_correct/total_fields*100:.2f}%")


if __name__ == '__main__':
    main()
