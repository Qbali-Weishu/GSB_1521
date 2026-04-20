import os
import json
import pandas as pd
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass


@dataclass
class FieldAccuracy:
    field_name: str
    total: int = 0
    correct: int = 0
    accuracy: float = 0.0


class InvoiceOCRTest:
    def __init__(self, invoices_dir: str = "demo_invoices"):
        self.invoices_dir = invoices_dir
        self.ground_truth_path = os.path.join(invoices_dir, "ground_truth.json")
        self.ground_truth: List[Dict] = []
        
    def load_ground_truth(self) -> List[Dict]:
        if not os.path.exists(self.ground_truth_path):
            raise FileNotFoundError(f"真实数据文件不存在: {self.ground_truth_path}")
        
        with open(self.ground_truth_path, 'r', encoding='utf-8') as f:
            self.ground_truth = json.load(f)
        
        return self.ground_truth
    
    def get_ground_truth_by_filename(self, filename: str) -> Optional[Dict]:
        for item in self.ground_truth:
            if item.get('filename') == filename:
                return item
        return None
    
    def compare_fields(self, recognized: Dict, ground_truth: Dict) -> Dict[str, bool]:
        results = {}
        
        results['invoice_code'] = self._compare_string(
            recognized.get('invoice_code'),
            ground_truth.get('invoice_code')
        )
        
        results['invoice_number'] = self._compare_string(
            recognized.get('invoice_number'),
            ground_truth.get('invoice_number')
        )
        
        results['invoice_date'] = self._compare_date(
            recognized.get('invoice_date'),
            ground_truth.get('invoice_date')
        )
        
        results['buyer_name'] = self._compare_string(
            recognized.get('buyer_name'),
            ground_truth.get('buyer_name')
        )
        
        results['buyer_tax_id'] = self._compare_string(
            recognized.get('buyer_tax_id'),
            ground_truth.get('buyer_tax_id')
        )
        
        results['amount_total'] = self._compare_float(
            recognized.get('amount_total'),
            ground_truth.get('amount_total')
        )
        
        results['tax_total'] = self._compare_float(
            recognized.get('tax_total'),
            ground_truth.get('tax_total')
        )
        
        return results
    
    def _compare_string(self, recognized: Any, expected: Any) -> bool:
        if recognized is None or expected is None:
            return False
        
        rec_str = str(recognized).strip()
        exp_str = str(expected).strip()
        
        return rec_str == exp_str
    
    def _compare_date(self, recognized: Any, expected: Any) -> bool:
        if recognized is None or expected is None:
            return False
        
        rec_str = str(recognized).strip()
        exp_str = str(expected).strip()
        
        import re
        rec_match = re.search(r'(\d{4})[\s年\-/\.](\d{1,2})[\s月\-/\.](\d{1,2})', rec_str)
        exp_match = re.search(r'(\d{4})[\s年\-/\.](\d{1,2})[\s月\-/\.](\d{1,2})', exp_str)
        
        if rec_match and exp_match:
            rec_date = f"{rec_match.group(1)}-{int(rec_match.group(2)):02d}-{int(rec_match.group(3)):02d}"
            exp_date = f"{exp_match.group(1)}-{int(exp_match.group(2)):02d}-{int(exp_match.group(3)):02d}"
            return rec_date == exp_date
        
        return rec_str == exp_str
    
    def _compare_float(self, recognized: Any, expected: Any) -> bool:
        if recognized is None or expected is None:
            return False
        
        try:
            rec_float = float(recognized)
            exp_float = float(expected)
            
            return abs(rec_float - exp_float) < 0.01
        except (ValueError, TypeError):
            return False
    
    def calculate_accuracy(self, all_results: List[Dict]) -> Tuple[Dict[str, FieldAccuracy], float]:
        field_names = [
            'invoice_code', 'invoice_number', 'invoice_date',
            'buyer_name', 'buyer_tax_id', 'amount_total', 'tax_total'
        ]
        
        field_accuracies: Dict[str, FieldAccuracy] = {
            name: FieldAccuracy(field_name=name) for name in field_names
        }
        
        total_fields = 0
        correct_fields = 0
        
        for result in all_results:
            comparisons = result.get('comparisons', {})
            
            for field_name, is_correct in comparisons.items():
                if field_name in field_accuracies:
                    field_accuracies[field_name].total += 1
                    total_fields += 1
                    
                    if is_correct:
                        field_accuracies[field_name].correct += 1
                        correct_fields += 1
        
        for field_name, acc in field_accuracies.items():
            if acc.total > 0:
                acc.accuracy = acc.correct / acc.total * 100
        
        overall_accuracy = (correct_fields / total_fields * 100) if total_fields > 0 else 0.0
        
        return field_accuracies, overall_accuracy
    
    def verify_excel_output(self, excel_path: str) -> Tuple[bool, List[str]]:
        if not os.path.exists(excel_path):
            return False, [f"Excel文件不存在: {excel_path}"]
        
        issues = []
        
        try:
            from openpyxl import load_workbook
            
            wb = load_workbook(excel_path)
            ws = wb['发票识别结果']
            
            required_columns = [
                '序号', '发票代码', '发票号码', '开票日期',
                '购买方名称', '购买方税号', '金额合计', '税额合计',
                '文件名', '校验状态', '校验错误', '置信度'
            ]
            
            header_row = next(ws.iter_rows(min_row=1, max_row=1, values_only=True))
            for col in required_columns:
                if col not in header_row:
                    issues.append(f"缺少必填列: {col}")
            
            col_indices = {}
            for idx, col_name in enumerate(header_row, 1):
                col_indices[col_name] = idx
            
            for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
                code_col_idx = col_indices.get('发票代码')
                if code_col_idx and code_col_idx <= len(row):
                    invoice_code = row[code_col_idx - 1]
                    if invoice_code:
                        invoice_code_str = str(invoice_code).strip()
                        if '.' in invoice_code_str:
                            invoice_code_str = invoice_code_str.split('.')[0]
                        if invoice_code_str:
                            if not (10 <= len(invoice_code_str) <= 12):
                                issues.append(f"第{row_idx}行: 发票代码长度异常: {invoice_code}")
                
                num_col_idx = col_indices.get('发票号码')
                if num_col_idx and num_col_idx <= len(row):
                    invoice_number = row[num_col_idx - 1]
                    if invoice_number:
                        invoice_number_str = str(invoice_number).strip()
                        if '.' in invoice_number_str:
                            invoice_number_str = invoice_number_str.split('.')[0]
                        if invoice_number_str:
                            if not (7 <= len(invoice_number_str) <= 10):
                                issues.append(f"第{row_idx}行: 发票号码长度异常: {invoice_number}")
                
                amount_col_idx = col_indices.get('金额合计')
                if amount_col_idx and amount_col_idx <= len(row):
                    amount_total = row[amount_col_idx - 1]
                    if amount_total is not None and amount_total != '':
                        try:
                            float(amount_total)
                        except (ValueError, TypeError):
                            issues.append(f"第{row_idx}行: 金额合计格式异常: {amount_total}")
                
                tax_col_idx = col_indices.get('税额合计')
                if tax_col_idx and tax_col_idx <= len(row):
                    tax_total = row[tax_col_idx - 1]
                    if tax_total is not None and tax_total != '':
                        try:
                            float(tax_total)
                        except (ValueError, TypeError):
                            issues.append(f"第{row_idx}行: 税额合计格式异常: {tax_total}")
            
            wb.close()
            return len(issues) == 0, issues
            
        except Exception as e:
            return False, [f"读取Excel文件时出错: {e}"]
    
    def print_test_report(self, field_accuracies: Dict[str, FieldAccuracy], 
                          overall_accuracy: float, 
                          excel_valid: bool, 
                          excel_issues: List[str],
                          all_results: List[Dict]):
        print("\n" + "=" * 80)
        print("发票OCR识别测试报告")
        print("=" * 80)
        
        print(f"\n测试样本总数: {len(all_results)}")
        
        by_type = {}
        for result in all_results:
            inv_type = result.get('type', 'unknown')
            if inv_type not in by_type:
                by_type[inv_type] = {'total': 0, 'correct_fields': 0, 'total_fields': 0}
            by_type[inv_type]['total'] += 1
            
            comparisons = result.get('comparisons', {})
            for is_correct in comparisons.values():
                by_type[inv_type]['total_fields'] += 1
                if is_correct:
                    by_type[inv_type]['correct_fields'] += 1
        
        print("\n按类型统计:")
        for inv_type, stats in by_type.items():
            type_acc = (stats['correct_fields'] / stats['total_fields'] * 100) if stats['total_fields'] > 0 else 0
            print(f"  - {inv_type}: {stats['total']} 张, 准确率: {type_acc:.2f}%")
        
        print("\n" + "-" * 80)
        print("各字段识别准确率:")
        print("-" * 80)
        
        field_display_names = {
            'invoice_code': '发票代码',
            'invoice_number': '发票号码',
            'invoice_date': '开票日期',
            'buyer_name': '购买方名称',
            'buyer_tax_id': '购买方税号',
            'amount_total': '金额合计',
            'tax_total': '税额合计'
        }
        
        for field_name, acc in field_accuracies.items():
            display_name = field_display_names.get(field_name, field_name)
            print(f"  {display_name}: {acc.correct}/{acc.total} ({acc.accuracy:.2f}%)")
        
        print("\n" + "-" * 80)
        print(f"整体准确率: {overall_accuracy:.2f}%")
        print("-" * 80)
        
        target_accuracy = 95.0
        if overall_accuracy >= target_accuracy:
            print(f"✓ 达标: 整体准确率 {overall_accuracy:.2f}% >= {target_accuracy}%")
        else:
            print(f"✗ 未达标: 整体准确率 {overall_accuracy:.2f}% < {target_accuracy}%")
        
        print("\n" + "-" * 80)
        print("Excel输出验证:")
        print("-" * 80)
        
        if excel_valid:
            print("✓ Excel文件格式验证通过")
        else:
            print("✗ Excel文件格式验证失败:")
            for issue in excel_issues:
                print(f"  - {issue}")
        
        print("\n" + "=" * 80)


def run_test(invoices_dir: str = "demo_invoices", 
             output_excel: str = "invoice_results.xlsx") -> Tuple[float, bool]:
    from invoice_ocr import InvoiceOCRTool
    
    print("=" * 80)
    print("开始运行发票OCR识别测试")
    print("=" * 80)
    
    tester = InvoiceOCRTest(invoices_dir)
    
    print(f"\n加载真实数据...")
    ground_truth = tester.load_ground_truth()
    print(f"已加载 {len(ground_truth)} 条真实数据记录")
    
    print(f"\n初始化OCR工具...")
    tool = InvoiceOCRTool(use_gpu=False, dpi=300, debug=False)
    
    print(f"\n开始识别发票...")
    invoices = tool.process_directory(invoices_dir)
    print(f"成功识别 {len(invoices)} 个发票")
    
    print(f"\n导出识别结果到Excel...")
    tool.export_results(invoices, output_excel, include_summary=True)
    print(f"结果已导出到: {output_excel}")
    
    print(f"\n对比识别结果与真实数据...")
    all_results = []
    
    for invoice in invoices:
        filename = invoice.file_name
        if not filename:
            continue
        
        gt = tester.get_ground_truth_by_filename(filename)
        if not gt:
            continue
        
        recognized = {
            'invoice_code': invoice.invoice_code,
            'invoice_number': invoice.invoice_number,
            'invoice_date': invoice.invoice_date,
            'buyer_name': invoice.buyer_name,
            'buyer_tax_id': invoice.buyer_tax_id,
            'amount_total': invoice.amount_total,
            'tax_total': invoice.tax_total,
        }
        
        comparisons = tester.compare_fields(recognized, gt)
        
        all_results.append({
            'filename': filename,
            'type': gt.get('type', 'unknown'),
            'ground_truth': gt,
            'recognized': recognized,
            'comparisons': comparisons
        })
    
    print(f"已对比 {len(all_results)} 个发票")
    
    field_accuracies, overall_accuracy = tester.calculate_accuracy(all_results)
    
    excel_valid, excel_issues = tester.verify_excel_output(output_excel)
    
    tester.print_test_report(
        field_accuracies, 
        overall_accuracy, 
        excel_valid, 
        excel_issues,
        all_results
    )
    
    return overall_accuracy, excel_valid


if __name__ == '__main__':
    import sys
    
    invoices_dir = sys.argv[1] if len(sys.argv) > 1 else "demo_invoices"
    output_excel = sys.argv[2] if len(sys.argv) > 2 else "test_results.xlsx"
    
    run_test(invoices_dir, output_excel)
