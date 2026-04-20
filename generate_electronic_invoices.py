#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成电子发票（文本PDF）
"""

import os
import random
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from faker import Faker

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

fake = Faker('zh_CN')

try:
    chinese_font = "/System/Library/Fonts/PingFang.ttc"
    if not os.path.exists(chinese_font):
        chinese_font = "/System/Library/Fonts/STHeiti Light.ttc"
    if not os.path.exists(chinese_font):
        chinese_font = "/System/Library/Fonts/Helvetica.ttc"
except:
    chinese_font = None


class InvoiceData:
    def __init__(self):
        self.invoice_code: str = ""
        self.invoice_number: str = ""
        self.invoice_date: str = ""
        self.buyer_name: str = ""
        self.buyer_tax_id: str = ""
        self.amount_total: float = 0.0
        self.tax_total: float = 0.0
        
    @classmethod
    def generate(cls) -> 'InvoiceData':
        invoice = cls()
        
        invoice.invoice_code = ''.join([str(random.randint(0, 9)) for _ in range(12)])
        
        invoice.invoice_number = ''.join([str(random.randint(0, 9)) for _ in range(8)])
        
        start_date = datetime(2023, 1, 1)
        end_date = datetime.now()
        days = (end_date - start_date).days
        random_date = start_date + timedelta(days=random.randint(0, days))
        invoice.invoice_date = random_date.strftime("%Y年%m月%d日")
        
        invoice.buyer_name = fake.company()
        
        prefix = random.choice(['91', '92', '93'])
        province_code = ''.join([str(random.randint(0, 9)) for _ in range(6)])
        org_code = ''.join([str(random.randint(0, 9)) for _ in range(9)])
        check_digit = str(random.randint(0, 9))
        invoice.buyer_tax_id = prefix + province_code + org_code + check_digit
        
        invoice.amount_total = round(random.uniform(100.0, 50000.0), 2)
        
        tax_rate = random.choice([0.06, 0.09, 0.13])
        invoice.tax_total = round(invoice.amount_total * tax_rate, 2)
        
        return invoice
    
    def to_dict(self) -> Dict:
        return {
            'invoice_code': self.invoice_code,
            'invoice_number': self.invoice_number,
            'invoice_date': self.invoice_date,
            'buyer_name': self.buyer_name,
            'buyer_tax_id': self.buyer_tax_id,
            'amount_total': self.amount_total,
            'tax_total': self.tax_total,
        }


class ElectronicInvoiceGenerator:
    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        self.font_name = "ChineseFont"
        if chinese_font and os.path.exists(chinese_font):
            try:
                pdfmetrics.registerFont(TTFont(self.font_name, chinese_font))
            except:
                self.font_name = "Helvetica"
        else:
            self.font_name = "Helvetica"
    
    def generate_text_pdf(self, invoice: InvoiceData, filename: str) -> str:
        pdf_path = os.path.join(self.output_dir, filename)
        
        c = canvas.Canvas(pdf_path, pagesize=A4)
        width, height = A4
        
        y = height - 80
        
        c.setFont(self.font_name, 24)
        c.drawCentredString(width / 2, y, "增值税电子普通发票")
        y -= 60
        
        c.setFont(self.font_name, 10)
        c.drawString(50, y, "开票日期：" + invoice.invoice_date)
        c.drawString(300, y, "发票代码：" + invoice.invoice_code)
        c.drawString(500, y, "发票号码：" + invoice.invoice_number)
        y -= 50
        
        c.setFont(self.font_name, 14)
        c.drawString(50, y, "购买方信息")
        y -= 30
        
        c.setFont(self.font_name, 12)
        c.drawString(70, y, "名称：" + invoice.buyer_name)
        y -= 25
        c.drawString(70, y, "纳税人识别号：" + invoice.buyer_tax_id)
        y -= 25
        c.drawString(70, y, "地址、电话：北京市朝阳区建国路88号 010-88888888")
        y -= 25
        c.drawString(70, y, "开户行及账号：中国工商银行北京分行")
        y -= 50
        
        c.setFont(self.font_name, 14)
        c.drawString(50, y, "金额合计")
        y -= 35
        
        c.setFont(self.font_name, 12)
        total_amount = invoice.amount_total + invoice.tax_total
        
        c.drawString(70, y, f"金额：￥{invoice.amount_total:.2f}")
        c.drawString(300, y, f"税额：￥{invoice.tax_total:.2f}")
        y -= 30
        
        c.setFont(self.font_name, 12)
        c.drawString(70, y, f"价税合计（大写）：￥{total_amount:.2f}")
        y -= 40
        
        c.setFont(self.font_name, 10)
        c.drawString(50, y, "销售方信息")
        y -= 20
        c.drawString(70, y, "名称：示例有限公司")
        y -= 15
        c.drawString(70, y, "纳税人识别号：91110101MA00XXXXX")
        
        c.showPage()
        c.save()
        
        return pdf_path


def generate_all_invoices(output_dir: str = "demo_invoices", count: int = 30, noisy_count: int = 5, electronic_count: int = 10) -> Tuple[List[Dict], str]:
    from generate_demo_invoices import ImprovedInvoiceGenerator, InvoiceData as ScannedInvoiceData
    
    invoices_data = []
    
    scanned_count = count - electronic_count
    normal_scanned_count = scanned_count - noisy_count
    
    print(f"计划生成:")
    print(f"  - 电子发票 (文本PDF): {electronic_count} 张")
    print(f"  - 普通扫描件 (图片PDF): {normal_scanned_count} 张")
    print(f"  - 带噪声扫描件 (图片PDF): {noisy_count} 张")
    
    electronic_generator = ElectronicInvoiceGenerator(output_dir)
    scanned_generator = ImprovedInvoiceGenerator(output_dir)
    
    idx = 1
    
    for i in range(electronic_count):
        invoice_data = InvoiceData.generate()
        filename = f"invoice_{idx:03d}_electronic.pdf"
        invoice_type = "electronic"
        
        pdf_path = electronic_generator.generate_text_pdf(invoice_data, filename)
        
        invoice_dict = invoice_data.to_dict()
        invoice_dict['filename'] = filename
        invoice_dict['file_path'] = pdf_path
        invoice_dict['type'] = invoice_type
        invoices_data.append(invoice_dict)
        
        print(f"生成: {filename} (类型: {invoice_type})")
        idx += 1
    
    for i in range(noisy_count):
        invoice_data = ScannedInvoiceData.generate()
        filename = f"invoice_{idx:03d}_scanned_noisy.pdf"
        invoice_type = "scanned_noisy"
        
        add_skew = True
        add_noise = True
        
        pdf_path = scanned_generator.generate_invoice(
            invoice_data, filename, 
            add_skew=add_skew, add_noise=add_noise
        )
        
        invoice_dict = invoice_data.to_dict()
        invoice_dict['filename'] = filename
        invoice_dict['file_path'] = pdf_path
        invoice_dict['type'] = invoice_type
        invoices_data.append(invoice_dict)
        
        print(f"生成: {filename} (类型: {invoice_type})")
        idx += 1
    
    for i in range(normal_scanned_count):
        invoice_data = ScannedInvoiceData.generate()
        filename = f"invoice_{idx:03d}_scanned.pdf"
        invoice_type = "scanned"
        
        add_skew = False
        add_noise = False
        
        pdf_path = scanned_generator.generate_invoice(
            invoice_data, filename, 
            add_skew=add_skew, add_noise=add_noise
        )
        
        invoice_dict = invoice_data.to_dict()
        invoice_dict['filename'] = filename
        invoice_dict['file_path'] = pdf_path
        invoice_dict['type'] = invoice_type
        invoices_data.append(invoice_dict)
        
        print(f"生成: {filename} (类型: {invoice_type})")
        idx += 1
    
    ground_truth_path = os.path.join(output_dir, "ground_truth.json")
    with open(ground_truth_path, 'w', encoding='utf-8') as f:
        json.dump(invoices_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n共生成 {len(invoices_data)} 张模拟发票:")
    print(f"  - 电子发票 (文本PDF): {electronic_count} 张")
    print(f"  - 普通扫描件 (图片PDF): {normal_scanned_count} 张")
    print(f"  - 带噪声扫描件 (图片PDF): {noisy_count} 张")
    print(f"发票目录: {output_dir}")
    print(f"真实数据文件: {ground_truth_path}")
    
    return invoices_data, output_dir


if __name__ == '__main__':
    generate_all_invoices(count=30, noisy_count=5, electronic_count=10)
