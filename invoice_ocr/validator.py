import re
from datetime import datetime
from typing import List, Optional
from .invoice_parser import InvoiceInfo


class InvoiceValidator:
    def __init__(self):
        self.errors = []

    def validate(self, invoice: InvoiceInfo) -> List[str]:
        errors = []
        
        errors.extend(self._validate_invoice_code(invoice.invoice_code))
        errors.extend(self._validate_invoice_number(invoice.invoice_number))
        errors.extend(self._validate_invoice_date(invoice.invoice_date))
        errors.extend(self._validate_buyer_tax_id(invoice.buyer_tax_id))
        errors.extend(self._validate_amounts(invoice.amount_total, invoice.tax_total))
        
        invoice.validation_errors = errors
        return errors

    def _validate_invoice_code(self, code: Optional[str]) -> List[str]:
        errors = []
        
        if not code:
            errors.append("发票代码为空")
            return errors
        
        code = code.strip()
        
        if not re.match(r'^\d{10,12}$', code):
            errors.append(f"发票代码格式错误: {code} (应为10-12位数字)")
        
        return errors

    def _validate_invoice_number(self, number: Optional[str]) -> List[str]:
        errors = []
        
        if not number:
            errors.append("发票号码为空")
            return errors
        
        number = number.strip()
        
        if not re.match(r'^\d{8,10}$', number):
            errors.append(f"发票号码格式错误: {number} (应为8-10位数字)")
        
        return errors

    def _validate_invoice_date(self, date_str: Optional[str]) -> List[str]:
        errors = []
        
        if not date_str:
            errors.append("开票日期为空")
            return errors
        
        date_str = date_str.strip()
        
        parsed_date = self._parse_date(date_str)
        
        if not parsed_date:
            errors.append(f"开票日期格式错误: {date_str}")
            return errors
        
        today = datetime.now()
        min_date = datetime(2015, 1, 1)
        
        if parsed_date < min_date:
            errors.append(f"开票日期早于2015年: {date_str}")
        
        if parsed_date > today:
            errors.append(f"开票日期晚于当前日期: {date_str}")
        
        return errors

    def _validate_buyer_tax_id(self, tax_id: Optional[str]) -> List[str]:
        errors = []
        
        if not tax_id:
            errors.append("购买方税号为空")
            return errors
        
        tax_id = tax_id.strip()
        
        if not re.match(r'^[A-Z0-9]{15,20}$', tax_id):
            errors.append(f"购买方税号格式错误: {tax_id} (应为15-20位大写字母或数字)")
        
        return errors

    def _validate_amounts(self, amount: Optional[float], tax: Optional[float]) -> List[str]:
        errors = []
        
        if amount is None:
            errors.append("金额合计为空")
        elif amount < 0:
            errors.append(f"金额合计为负数: {amount}")
        
        if tax is None:
            errors.append("税额合计为空")
        elif tax < 0:
            errors.append(f"税额合计为负数: {tax}")
        
        return errors

    def _parse_date(self, date_str: str) -> Optional[datetime]:
        formats = [
            "%Y年%m月%d日",
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%Y.%m.%d",
            "%Y年 %m月 %d日",
        ]
        
        cleaned = date_str.replace(' ', '')
        
        for fmt in formats:
            try:
                return datetime.strptime(cleaned, fmt)
            except ValueError:
                continue
        
        match = re.search(r'(\d{4})[\s年\-/\.](\d{1,2})[\s月\-/\.](\d{1,2})', date_str)
        if match:
            try:
                year = int(match.group(1))
                month = int(match.group(2))
                day = int(match.group(3))
                return datetime(year, month, day)
            except ValueError:
                pass
        
        return None

    def is_valid(self, invoice: InvoiceInfo) -> bool:
        errors = self.validate(invoice)
        return len(errors) == 0
