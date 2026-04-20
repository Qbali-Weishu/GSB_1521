import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass


@dataclass
class InvoiceInfo:
    invoice_code: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    buyer_name: Optional[str] = None
    buyer_tax_id: Optional[str] = None
    amount_total: Optional[float] = None
    tax_total: Optional[float] = None
    file_name: Optional[str] = None
    validation_errors: List[str] = None
    confidence: float = 0.0

    def __post_init__(self):
        if self.validation_errors is None:
            self.validation_errors = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            '发票代码': self.invoice_code or '',
            '发票号码': self.invoice_number or '',
            '开票日期': self.invoice_date or '',
            '购买方名称': self.buyer_name or '',
            '购买方税号': self.buyer_tax_id or '',
            '金额合计': self.amount_total if self.amount_total is not None else '',
            '税额合计': self.tax_total if self.tax_total is not None else '',
            '文件名': self.file_name or '',
            '校验错误': '; '.join(self.validation_errors) if self.validation_errors else '',
            '置信度': f"{self.confidence:.2f}"
        }


class InvoiceParser:
    def __init__(self):
        self.patterns = {
            'invoice_code': [
                r'发票代码[:：\s]*([0-9]{10,12})',
                r'代码[:：\s]*([0-9]{10,12})',
                r'InvoiceCode[:：\s]*([0-9]{10,12})',
            ],
            'invoice_number': [
                r'发票号码[:：\s]*([0-9]{8,10})',
                r'号码[:：\s]*([0-9]{8,10})',
                r'InvoiceNo[:：\s]*([0-9]{8,10})',
            ],
            'invoice_date': [
                r'开票日期[:：\s]*(\d{4}[\s年\-/]\d{1,2}[\s月\-/]\d{1,2})',
                r'日期[:：\s]*(\d{4}[\s年\-/]\d{1,2}[\s月\-/]\d{1,2})',
                r'(\d{4}年\d{1,2}月\d{1,2}日)',
            ],
            'buyer_name': [
                r'购买方名称[:：\s]*([^\s\d\n]{2,50})',
                r'名称[:：\s]*([^\s\d\n]{2,50})(?=[\s\n]*(纳税人识别号|地址|开户行))',
                r'BuyerName[:：\s]*([^\n]{2,50})',
            ],
            'buyer_tax_id': [
                r'购买方纳税人识别号[:：\s]*([A-Z0-9]{15,20})',
                r'纳税人识别号[:：\s]*([A-Z0-9]{15,20})',
                r'税号[:：\s]*([A-Z0-9]{15,20})',
                r'TaxID[:：\s]*([A-Z0-9]{15,20})',
            ],
            'amount_total': [
                r'金额合计[:：\s]*[￥¥]?([0-9,]+\.?[0-9]*)',
                r'金额[:：\s]*[￥¥]?([0-9,]+\.?[0-9]*)(?=[\s\n]*税额)',
                r'Amount[:：\s]*[￥¥]?([0-9,]+\.?[0-9]*)',
            ],
            'tax_total': [
                r'税额合计[:：\s]*[￥¥]?([0-9,]+\.?[0-9]*)',
                r'税额[:：\s]*[￥¥]?([0-9,]+\.?[0-9]*)(?=[\s\n]*(价税合计|￥))',
                r'Tax[:：\s]*[￥¥]?([0-9,]+\.?[0-9]*)',
            ],
        }

    def parse(self, ocr_results: List[Dict[str, Any]], file_name: Optional[str] = None) -> InvoiceInfo:
        full_text = "\n".join([r['text'] for r in ocr_results])
        
        invoice = InvoiceInfo(file_name=file_name)
        
        invoice.invoice_code = self._extract_field(full_text, 'invoice_code')
        invoice.invoice_number = self._extract_field(full_text, 'invoice_number')
        invoice.invoice_date = self._extract_field(full_text, 'invoice_date')
        invoice.buyer_name = self._extract_buyer_name(full_text)
        invoice.buyer_tax_id = self._extract_field(full_text, 'buyer_tax_id')
        
        amount_str = self._extract_field(full_text, 'amount_total')
        if amount_str:
            invoice.amount_total = self._parse_amount(amount_str)
        
        tax_str = self._extract_field(full_text, 'tax_total')
        if tax_str:
            invoice.tax_total = self._parse_amount(tax_str)
        
        invoice.confidence = self._calculate_confidence(invoice, ocr_results)
        
        return invoice

    def parse_from_text(self, text: str, file_name: Optional[str] = None) -> InvoiceInfo:
        invoice = InvoiceInfo(file_name=file_name)
        
        invoice.invoice_code = self._extract_field(text, 'invoice_code')
        invoice.invoice_number = self._extract_field(text, 'invoice_number')
        invoice.invoice_date = self._extract_field(text, 'invoice_date')
        invoice.buyer_name = self._extract_buyer_name(text)
        invoice.buyer_tax_id = self._extract_field(text, 'buyer_tax_id')
        
        amount_str = self._extract_field(text, 'amount_total')
        if amount_str:
            invoice.amount_total = self._parse_amount(amount_str)
        
        tax_str = self._extract_field(text, 'tax_total')
        if tax_str:
            invoice.tax_total = self._parse_amount(tax_str)
        
        return invoice

    def _extract_field(self, text: str, field_name: str) -> Optional[str]:
        patterns = self.patterns.get(field_name, [])
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                result = match.group(1).strip()
                if result:
                    return result
        return None

    def _extract_buyer_name(self, text: str) -> Optional[str]:
        name_keywords = [
            r'购买方名称[:：\s]*([^\n\r\d]{2,50})',
            r'名称[:：\s]*([^\n\r\d]{2,50})(?=[\s\n]*(纳税人识别号|地址|开户行))',
            r'名称[:：\s]*([^\n\r]{2,50})',
        ]
        
        for pattern in name_keywords:
            match = re.search(pattern, text)
            if match:
                name = match.group(1).strip()
                name = re.sub(r'[：:]$', '', name).strip()
                if len(name) >= 2 and not re.match(r'^[\d\s]+$', name):
                    return name
        
        return None

    def _parse_amount(self, amount_str: str) -> Optional[float]:
        if not amount_str:
            return None
        
        cleaned = amount_str.replace(',', '').replace('￥', '').replace('¥', '').strip()
        
        try:
            return float(cleaned)
        except ValueError:
            return None

    def _calculate_confidence(self, invoice: InvoiceInfo, ocr_results: List[Dict[str, Any]]) -> float:
        filled_fields = 0
        total_fields = 7
        
        if invoice.invoice_code:
            filled_fields += 1
        if invoice.invoice_number:
            filled_fields += 1
        if invoice.invoice_date:
            filled_fields += 1
        if invoice.buyer_name:
            filled_fields += 1
        if invoice.buyer_tax_id:
            filled_fields += 1
        if invoice.amount_total is not None:
            filled_fields += 1
        if invoice.tax_total is not None:
            filled_fields += 1
        
        ocr_confidence = 0.0
        if ocr_results:
            avg_conf = sum(r.get('confidence', 0) for r in ocr_results) / len(ocr_results)
            ocr_confidence = avg_conf
        
        field_ratio = filled_fields / total_fields
        
        final_confidence = (field_ratio * 0.7) + (ocr_confidence * 0.3)
        
        return final_confidence
