import os
import random
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from faker import Faker
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import cv2

fake = Faker('zh_CN')

try:
    chinese_font = "/System/Library/Fonts/PingFang.ttc"
    if not os.path.exists(chinese_font):
        chinese_font = "/System/Library/Fonts/STHeiti Light.ttc"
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


class PDFInvoiceGenerator:
    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
    def generate_text_pdf(self, invoice: InvoiceData, filename: str) -> str:
        filepath = os.path.join(self.output_dir, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=A4)
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Title'],
            fontSize=24,
            spaceAfter=30,
            alignment=1
        )
        
        normal_style = ParagraphStyle(
            'NormalStyle',
            parent=styles['Normal'],
            fontSize=12,
            spaceAfter=6
        )
        
        elements = []
        
        elements.append(Paragraph("增值税普通发票", title_style))
        elements.append(Spacer(1, 20))
        
        info_data = [
            ["发票代码：", invoice.invoice_code, "发票号码：", invoice.invoice_number],
            ["开票日期：", invoice.invoice_date, "", ""],
        ]
        
        info_table = Table(info_data, colWidths=[100, 150, 100, 150])
        info_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 30))
        
        elements.append(Paragraph("购买方信息", ParagraphStyle(
            'BuyerTitle', parent=styles['Heading2'], fontSize=14, spaceAfter=12
        )))
        
        buyer_data = [
            ["名称：", invoice.buyer_name],
            ["纳税人识别号：", invoice.buyer_tax_id],
            ["地址、电话：", "北京市朝阳区建国路88号 010-88888888"],
            ["开户行及账号：", "中国工商银行北京分行 6222021234567890123"],
        ]
        
        buyer_table = Table(buyer_data, colWidths=[120, 350])
        buyer_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(buyer_table)
        elements.append(Spacer(1, 30))
        
        elements.append(Paragraph("货物或应税劳务、服务信息", ParagraphStyle(
            'GoodsTitle', parent=styles['Heading2'], fontSize=14, spaceAfter=12
        )))
        
        goods_data = [
            ["货物或应税劳务名称", "规格型号", "单位", "数量", "单价", "金额", "税率", "税额"],
            ["咨询服务费", "", "次", "1", f"{invoice.amount_total:.2f}", f"{invoice.amount_total:.2f}", f"{invoice.tax_total/invoice.amount_total*100:.0f}%", f"{invoice.tax_total:.2f}"],
            ["", "", "", "", "", "", "", ""],
            ["合计", "", "", "", "", f"{invoice.amount_total:.2f}", "", f"{invoice.tax_total:.2f}"],
        ]
        
        goods_table = Table(goods_data, colWidths=[100, 60, 50, 50, 80, 80, 50, 80])
        goods_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
        ]))
        elements.append(goods_table)
        elements.append(Spacer(1, 20))
        
        summary_data = [
            ["金额合计（大写）", f"¥{invoice.amount_total + invoice.tax_total:.2f}", "（小写）", f"¥{invoice.amount_total + invoice.tax_total:.2f}"],
        ]
        
        summary_table = Table(summary_data, colWidths=[150, 100, 80, 150])
        summary_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(summary_table)
        
        doc.build(elements)
        return filepath
    
    def generate_scanned_pdf(self, invoice: InvoiceData, filename: str, add_skew: bool = False, add_noise: bool = False) -> str:
        img = Image.new('RGB', (2480, 3508), color='white')
        draw = ImageDraw.Draw(img)
        
        try:
            font_title = ImageFont.truetype(chinese_font, 72)
            font_normal = ImageFont.truetype(chinese_font, 36)
            font_small = ImageFont.truetype(chinese_font, 28)
        except:
            font_title = ImageFont.load_default()
            font_normal = ImageFont.load_default()
            font_small = ImageFont.load_default()
        
        y_pos = 150
        draw.text((1240, y_pos), "增值税普通发票", font=font_title, fill='black', anchor='mm')
        
        y_pos += 150
        draw.text((200, y_pos), f"发票代码：{invoice.invoice_code}", font=font_normal, fill='black')
        draw.text((1300, y_pos), f"发票号码：{invoice.invoice_number}", font=font_normal, fill='black')
        
        y_pos += 80
        draw.text((200, y_pos), f"开票日期：{invoice.invoice_date}", font=font_normal, fill='black')
        
        y_pos += 120
        draw.text((200, y_pos), "购买方信息", font=font_normal, fill='black')
        
        y_pos += 80
        draw.text((200, y_pos), f"名称：{invoice.buyer_name}", font=font_small, fill='black')
        
        y_pos += 60
        draw.text((200, y_pos), f"纳税人识别号：{invoice.buyer_tax_id}", font=font_small, fill='black')
        
        y_pos += 60
        draw.text((200, y_pos), "地址、电话：北京市朝阳区建国路88号 010-88888888", font=font_small, fill='black')
        
        y_pos += 60
        draw.text((200, y_pos), "开户行及账号：中国工商银行北京分行 6222021234567890123", font=font_small, fill='black')
        
        y_pos += 120
        draw.text((200, y_pos), "货物或应税劳务、服务信息", font=font_normal, fill='black')
        
        y_pos += 80
        table_y_start = y_pos
        draw.rectangle([(200, y_pos), (2280, y_pos + 60)], outline='black')
        cols = [200, 600, 800, 950, 1150, 1450, 1700, 1950, 2280]
        for x in cols:
            draw.line([(x, y_pos), (x, y_pos + 60)], fill='black', width=2)
        
        headers = ["货物名称", "规格", "单位", "数量", "单价", "金额", "税率", "税额"]
        for i, h in enumerate(headers):
            x_center = (cols[i] + cols[i+1]) // 2
            draw.text((x_center, y_pos + 30), h, font=font_small, fill='black', anchor='mm')
        
        y_pos += 60
        draw.rectangle([(200, y_pos), (2280, y_pos + 50)], outline='black')
        for x in cols:
            draw.line([(x, y_pos), (x, y_pos + 50)], fill='black', width=2)
        
        row_data = ["咨询服务费", "", "次", "1", f"{invoice.amount_total:.2f}", f"{invoice.amount_total:.2f}", f"{invoice.tax_total/invoice.amount_total*100:.0f}%", f"{invoice.tax_total:.2f}"]
        for i, d in enumerate(row_data):
            x_center = (cols[i] + cols[i+1]) // 2
            draw.text((x_center, y_pos + 25), d, font=font_small, fill='black', anchor='mm')
        
        y_pos += 50
        draw.rectangle([(200, y_pos), (2280, y_pos + 50)], outline='black')
        for x in cols:
            draw.line([(x, y_pos), (x, y_pos + 50)], fill='black', width=2)
        
        totals = ["合计", "", "", "", "", f"{invoice.amount_total:.2f}", "", f"{invoice.tax_total:.2f}"]
        for i, t in enumerate(totals):
            x_center = (cols[i] + cols[i+1]) // 2
            draw.text((x_center, y_pos + 25), t, font=font_small, fill='black', anchor='mm')
        
        y_pos += 100
        draw.text((200, y_pos), f"金额合计（大写）：¥{invoice.amount_total + invoice.tax_total:.2f}", font=font_normal, fill='black')
        
        img_array = np.array(img)
        
        if add_skew or add_noise:
            if add_skew:
                angle = random.uniform(8, 20)
                if random.random() > 0.5:
                    angle = -angle
                
                h, w = img_array.shape[:2]
                center = (w // 2, h // 2)
                M = cv2.getRotationMatrix2D(center, angle, 1.0)
                
                cos = np.abs(M[0, 0])
                sin = np.abs(M[0, 1])
                new_w = int((h * sin) + (w * cos))
                new_h = int((h * cos) + (w * sin))
                
                M[0, 2] += (new_w / 2) - center[0]
                M[1, 2] += (new_h / 2) - center[1]
                
                img_array = cv2.warpAffine(
                    img_array, M, (new_w, new_h),
                    flags=cv2.INTER_CUBIC,
                    borderMode=cv2.BORDER_CONSTANT,
                    borderValue=(255, 255, 255)
                )
            
            if add_noise:
                row, col, ch = img_array.shape
                mean = 0
                var = random.randint(50, 150)
                sigma = var ** 0.5
                gauss = np.random.normal(mean, sigma, (row, col, ch))
                gauss = gauss.reshape(row, col, ch)
                img_array = img_array + gauss
                img_array = np.clip(img_array, 0, 255).astype(np.uint8)
                
                blur_kernel = random.randint(3, 7)
                if blur_kernel % 2 == 0:
                    blur_kernel += 1
                img_array = cv2.GaussianBlur(img_array, (blur_kernel, blur_kernel), 0)
        
        processed_img = Image.fromarray(img_array.astype(np.uint8))
        
        temp_img_path = os.path.join(self.output_dir, "temp_invoice.png")
        processed_img.save(temp_img_path, dpi=(300, 300))
        
        pdf_path = os.path.join(self.output_dir, filename)
        
        img_pdf = Image.open(temp_img_path)
        img_pdf.save(pdf_path, "PDF", resolution=300.0)
        
        if os.path.exists(temp_img_path):
            os.remove(temp_img_path)
        
        return pdf_path


def generate_all_invoices(output_dir: str = "demo_invoices", count: int = 30, noisy_count: int = 5) -> Tuple[List[Dict], str]:
    generator = PDFInvoiceGenerator(output_dir)
    
    invoices_data = []
    
    for i in range(count):
        invoice_data = InvoiceData.generate()
        
        add_skew = i < noisy_count
        add_noise = i < noisy_count
        
        is_electronic = (i >= noisy_count) and (i % 2 == 0)
        
        if is_electronic:
            filename = f"invoice_{i+1:03d}_electronic.pdf"
            pdf_path = generator.generate_text_pdf(invoice_data, filename)
            invoice_type = "electronic"
        else:
            if add_skew or add_noise:
                filename = f"invoice_{i+1:03d}_scanned_noisy.pdf"
            else:
                filename = f"invoice_{i+1:03d}_scanned.pdf"
            pdf_path = generator.generate_scanned_pdf(
                invoice_data, filename, 
                add_skew=add_skew, add_noise=add_noise
            )
            invoice_type = "scanned_noisy" if (add_skew or add_noise) else "scanned"
        
        invoice_dict = invoice_data.to_dict()
        invoice_dict['filename'] = filename
        invoice_dict['file_path'] = pdf_path
        invoice_dict['type'] = invoice_type
        invoices_data.append(invoice_dict)
        
        print(f"生成: {filename} (类型: {invoice_type})")
    
    import json
    ground_truth_path = os.path.join(output_dir, "ground_truth.json")
    with open(ground_truth_path, 'w', encoding='utf-8') as f:
        json.dump(invoices_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n共生成 {count} 张模拟发票，其中 {noisy_count} 张包含倾斜和噪声")
    print(f"发票目录: {output_dir}")
    print(f"真实数据文件: {ground_truth_path}")
    
    return invoices_data, output_dir


if __name__ == '__main__':
    generate_all_invoices(count=30, noisy_count=5)
