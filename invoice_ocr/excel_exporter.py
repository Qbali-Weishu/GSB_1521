import os
from typing import List, Optional
import pandas as pd
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.styles import numbers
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
        
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        wb = Workbook()
        
        ws_main = wb.active
        ws_main.title = '发票识别结果'
        
        for c_idx, header in enumerate(self.columns, 1):
            cell = ws_main.cell(row=1, column=c_idx, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            cell.font = Font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        code_col = None
        number_col = None
        tax_id_col = None
        for idx, col in enumerate(self.columns, 1):
            if col == '发票代码':
                code_col = idx
            elif col == '发票号码':
                number_col = idx
            elif col == '购买方税号':
                tax_id_col = idx
        
        for r_idx, row_data in enumerate(data, 2):
            for c_idx, col in enumerate(self.columns, 1):
                value = row_data.get(col, '')
                
                cell = ws_main.cell(row=r_idx, column=c_idx)
                
                if c_idx == code_col or c_idx == number_col or c_idx == tax_id_col:
                    if value and str(value).strip():
                        cell.value = str(value)
                        cell.number_format = '@'
                    else:
                        cell.value = ''
                else:
                    cell.value = value
                
                cell.alignment = Alignment(horizontal='center', vertical='center')
        
        for idx, col in enumerate(self.columns, 1):
            column_letter = chr(64 + idx)
            max_length = len(col)
            for row_data in data:
                val = row_data.get(col, '')
                if val is not None:
                    max_length = max(max_length, len(str(val)))
            ws_main.column_dimensions[column_letter].width = min(max_length + 2, 50)
        
        if len(invoices) > 0:
            total_count = len(invoices)
            valid_count = sum(1 for inv in invoices if len(inv.validation_errors) == 0)
            invalid_count = total_count - valid_count
            
            total_amount = sum(inv.amount_total for inv in invoices if inv.amount_total is not None)
            total_tax = sum(inv.tax_total for inv in invoices if inv.tax_total is not None)
            
            ws_summary = wb.create_sheet('统计汇总')
            
            summary_data = [
                ['统计项', '数值'],
                ['总发票数', total_count],
                ['校验通过数', valid_count],
                ['校验失败数', invalid_count],
                ['金额合计', total_amount],
                ['税额合计', total_tax],
                ['价税合计', total_amount + total_tax],
            ]
            
            for r_idx, row in enumerate(summary_data, 1):
                for c_idx, value in enumerate(row, 1):
                    cell = ws_summary.cell(row=r_idx, column=c_idx, value=value)
                    if r_idx == 1:
                        cell.font = Font(bold=True)
                        cell.fill = PatternFill(start_color="70AD47", end_color="70AD47", fill_type="solid")
                        cell.font = Font(bold=True, color="FFFFFF")
                    cell.alignment = Alignment(horizontal='center', vertical='center')
            
            ws_summary.column_dimensions['A'].width = 15
            ws_summary.column_dimensions['B'].width = 20
        
        wb.save(output_path)
        
        return output_path

    def export_summary(self, invoices: List[InvoiceInfo], output_path: str) -> str:
        return self.export(invoices, output_path)
