import os
import random
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from faker import Faker
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import cv2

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


class ImprovedInvoiceGenerator:
    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
    def _get_font(self, size: int):
        try:
            if chinese_font and os.path.exists(chinese_font):
                return ImageFont.truetype(chinese_font, size)
        except:
            pass
        return ImageFont.load_default()
    
    def generate_invoice_image(self, invoice: InvoiceData, add_skew: bool = False, add_noise: bool = False) -> np.ndarray:
        img_width = 2480
        img_height = 3508
        img = Image.new('RGB', (img_width, img_height), color='white')
        draw = ImageDraw.Draw(img)
        
        font_title = self._get_font(90)
        font_large = self._get_font(52)
        font_normal = self._get_font(42)
        font_small = self._get_font(36)
        
        y = 120
        title = "增值税普通发票"
        bbox = draw.textbbox((0, 0), title, font=font_title)
        text_width = bbox[2] - bbox[0]
        x = (img_width - text_width) // 2
        draw.text((x, y), title, font=font_title, fill='black')
        y += 150
        
        draw.line([(100, y), (img_width - 100, y)], fill='gray', width=2)
        y += 40
        
        line1_texts = [
            ("发票代码：", 150),
            (invoice.invoice_code, 400),
            ("发票号码：", 900),
            (invoice.invoice_number, 1150),
        ]
        for text, x in line1_texts:
            draw.text((x, y), text, font=font_normal, fill='black')
        y += 80
        
        line2_texts = [
            ("开票日期：", 150),
            (invoice.invoice_date, 400),
        ]
        for text, x in line2_texts:
            draw.text((x, y), text, font=font_normal, fill='black')
        y += 120
        
        draw.line([(100, y), (img_width - 100, y)], fill='gray', width=2)
        y += 60
        
        draw.text((150, y), "购买方信息", font=font_large, fill='black')
        y += 80
        
        buyer_info = [
            ("名称：", invoice.buyer_name),
            ("纳税人识别号：", invoice.buyer_tax_id),
            ("地址、电话：", "北京市朝阳区建国路88号 010-88888888"),
            ("开户行及账号：", "中国工商银行北京分行 6222021234567890123"),
        ]
        
        for label, value in buyer_info:
            draw.text((150, y), label, font=font_normal, fill='black')
            label_bbox = draw.textbbox((0, 0), label, font=font_normal)
            value_x = 150 + label_bbox[2] - label_bbox[0] + 20
            draw.text((value_x, y), value, font=font_normal, fill='black')
            y += 70
        
        y += 60
        draw.line([(100, y), (img_width - 100, y)], fill='gray', width=2)
        y += 60
        
        draw.text((150, y), "金额合计", font=font_large, fill='black')
        y += 80
        
        amount_text = f"金额：￥{invoice.amount_total:.2f}"
        tax_text = f"税额：￥{invoice.tax_total:.2f}"
        
        draw.text((150, y), amount_text, font=font_normal, fill='black')
        draw.text((900, y), tax_text, font=font_normal, fill='black')
        y += 80
        
        total_amount = invoice.amount_total + invoice.tax_total
        total_text = f"价税合计（大写）：￥{total_amount:.2f}"
        draw.text((150, y), total_text, font=font_large, fill='black')
        
        img_array = np.array(img)
        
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
            var = random.randint(30, 80)
            sigma = var ** 0.5
            gauss = np.random.normal(mean, sigma, (row, col, ch))
            img_array = img_array + gauss
            img_array = np.clip(img_array, 0, 255).astype(np.uint8)
            
            blur_kernel = random.randint(3, 5)
            if blur_kernel % 2 == 0:
                blur_kernel += 1
            img_array = cv2.GaussianBlur(img_array, (blur_kernel, blur_kernel), 0)
        
        return img_array.astype(np.uint8)
    
    def save_image_as_pdf(self, image_array: np.ndarray, pdf_path: str):
        img = Image.fromarray(image_array)
        img.save(pdf_path, "PDF", resolution=300.0)
        return pdf_path
    
    def generate_invoice(self, invoice: InvoiceData, filename: str, add_skew: bool = False, add_noise: bool = False) -> str:
        img_array = self.generate_invoice_image(invoice, add_skew=add_skew, add_noise=add_noise)
        pdf_path = os.path.join(self.output_dir, filename)
        self.save_image_as_pdf(img_array, pdf_path)
        return pdf_path


def generate_all_invoices(output_dir: str = "demo_invoices", count: int = 30, noisy_count: int = 5) -> Tuple[List[Dict], str]:
    generator = ImprovedInvoiceGenerator(output_dir)
    
    invoices_data = []
    
    for i in range(count):
        invoice_data = InvoiceData.generate()
        
        add_skew = i < noisy_count
        add_noise = i < noisy_count
        
        if add_skew or add_noise:
            filename = f"invoice_{i+1:03d}_scanned_noisy.pdf"
            invoice_type = "scanned_noisy"
        else:
            filename = f"invoice_{i+1:03d}_scanned.pdf"
            invoice_type = "scanned"
        
        pdf_path = generator.generate_invoice(
            invoice_data, filename, 
            add_skew=add_skew, add_noise=add_noise
        )
        
        invoice_dict = invoice_data.to_dict()
        invoice_dict['filename'] = filename
        invoice_dict['file_path'] = pdf_path
        invoice_dict['type'] = invoice_type
        invoices_data.append(invoice_dict)
        
        print(f"生成: {filename} (类型: {invoice_type})")
    
    ground_truth_path = os.path.join(output_dir, "ground_truth.json")
    with open(ground_truth_path, 'w', encoding='utf-8') as f:
        json.dump(invoices_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n共生成 {count} 张模拟发票，其中 {noisy_count} 张包含倾斜和噪声")
    print(f"发票目录: {output_dir}")
    print(f"真实数据文件: {ground_truth_path}")
    
    return invoices_data, output_dir


if __name__ == '__main__':
    generate_all_invoices(count=30, noisy_count=5)
