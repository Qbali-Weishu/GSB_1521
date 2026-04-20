import os
from typing import List, Optional
import pandas as pd
from .invoice_parser import InvoiceInfo


class ExcelExporter:
    def __init__(self):
        self.columns = [
            '序号', '发票代码', '发票号码', '开票日期',
            '购买方名称', '购买方税号', '金额合计', '税额合计',
            '文件名', '校验状态', '校验错误', '置信度'
        ]

    def export(self, invoices: List[InvoiceInfo], output_path: str) -> str:
        data = []
        
        for idx, invoice in enumerate(invoices, 1):
            validation_status = '通过' if len(invoice.validation_errors) == 0 else '失败'
            
            row = {
                '序号': idx,
                '发票代码': invoice.invoice_code or '',
                '发票号码': invoice.invoice_number or '',
                '开票日期': invoice.invoice_date or '',
                '购买方名称': invoice.buyer_name or '',
                '购买方税号': invoice.buyer_tax_id or '',
                '金额合计': invoice.amount_total if invoice.amount_total is not None else '',
                '税额合计': invoice.tax_total if invoice.tax_total is not None else '',
                '文件名': invoice.file_name or '',
                '校验状态': validation_status,
                '校验错误': '; '.join(invoice.validation_errors) if invoice.validation_errors else '',
                '置信度': f"{invoice.confidence:.2f}"
            }
            data.append(row)
        
        df = pd.DataFrame(data, columns=self.columns)
        
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='发票识别结果')
            
            worksheet = writer.sheets['发票识别结果']
            
            for idx, col in enumerate(self.columns):
                column_letter = chr(65 + idx)
                max_length = max(
                    df[col].astype(str).apply(len).max(),
                    len(col)
                )
                worksheet.column_dimensions[column_letter].width = min(max_length + 2, 50)
        
        return output_path

    def export_summary(self, invoices: List[InvoiceInfo], output_path: str) -> str:
        total_count = len(invoices)
        valid_count = sum(1 for inv in invoices if len(inv.validation_errors) == 0)
        invalid_count = total_count - valid_count
        
        total_amount = sum(inv.amount_total for inv in invoices if inv.amount_total is not None)
        total_tax = sum(inv.tax_total for inv in invoices if inv.tax_total is not None)
        
        summary_data = [
            {'统计项': '总发票数', '数值': total_count},
            {'统计项': '校验通过数', '数值': valid_count},
            {'统计项': '校验失败数', '数值': invalid_count},
            {'统计项': '金额合计', '数值': total_amount},
            {'统计项': '税额合计', '数值': total_tax},
        ]
        
        df_summary = pd.DataFrame(summary_data)
        
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        self.export(invoices, output_path)
        
        from openpyxl import load_workbook
        
        book = load_workbook(output_path)
        with pd.ExcelWriter(output_path, engine='openpyxl', mode='a') as writer:
            df_summary.to_excel(writer, index=False, sheet_name='统计汇总')
        
        return output_path
