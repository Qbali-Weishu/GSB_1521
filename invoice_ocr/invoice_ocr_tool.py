import os
import sys
from typing import List, Optional
import click

from .pdf_handler import PDFHandler
from .image_preprocessor import ImagePreprocessor
from .ocr_engine import OCREngine
from .invoice_parser import CoordinateBasedParser, InvoiceInfo
from .validator import InvoiceValidator
from .excel_exporter import ExcelExporter


class InvoiceOCRTool:
    def __init__(self, use_gpu: bool = False, dpi: int = 300, debug: bool = False):
        self.use_gpu = use_gpu
        self.dpi = dpi
        self.debug = debug
        
        self.pdf_handler = PDFHandler(dpi=dpi)
        self.preprocessor = ImagePreprocessor(debug=debug)
        self.ocr_engine: Optional[OCREngine] = None
        self.parser = CoordinateBasedParser()
        self.validator = InvoiceValidator()
        self.excel_exporter = ExcelExporter()

    def _init_ocr(self):
        if self.ocr_engine is None:
            self.ocr_engine = OCREngine(use_gpu=self.use_gpu, lang="ch")

    def process_single_file(self, pdf_path: str) -> Optional[InvoiceInfo]:
        if not os.path.exists(pdf_path):
            click.echo(f"文件不存在: {pdf_path}")
            return None
        
        file_name = os.path.basename(pdf_path)
        
        try:
            if self.pdf_handler.is_text_pdf(pdf_path):
                text = self.pdf_handler.extract_text_directly(pdf_path)
                if text:
                    invoice = self.parser.parse_from_plain_text(text, file_name=file_name)
                    self.validator.validate(invoice)
                    return invoice
            
            self._init_ocr()
            
            images = self.pdf_handler.pdf_to_images(pdf_path)
            
            if not images:
                click.echo(f"无法从PDF中提取图像: {file_name}")
                return None
            
            for image in images:
                invoice_original = self._try_recognize(image, preprocess=False, file_name=file_name)
                score_original = self._score_invoice(invoice_original)
                
                if score_original >= 50:
                    return invoice_original
                
                invoice_processed = self._try_recognize(image, preprocess=True, file_name=file_name)
                score_processed = self._score_invoice(invoice_processed)
                
                if score_processed > score_original:
                    return invoice_processed
                else:
                    return invoice_original
            
            return None
            
        except Exception as e:
            click.echo(f"处理文件 {file_name} 时出错: {e}")
            if self.debug:
                import traceback
                traceback.print_exc()
            return None
    
    def _try_recognize(self, image, preprocess: bool, file_name: str) -> Optional[InvoiceInfo]:
        try:
            if preprocess:
                processed_image = self.preprocessor.preprocess(image)
                ocr_results = self.ocr_engine.recognize(processed_image)
            else:
                ocr_results = self.ocr_engine.recognize(image)
            
            invoice = self.parser.parse_from_ocr_results(ocr_results, file_name=file_name)
            self.validator.validate(invoice)
            
            return invoice
        except Exception as e:
            if self.debug:
                print(f"识别失败 (preprocess={preprocess}): {e}")
            return None
    
    def _score_invoice(self, invoice: Optional[InvoiceInfo]) -> int:
        if invoice is None:
            return -1
        
        score = 0
        
        if invoice.invoice_code:
            code_len = len(invoice.invoice_code)
            if 10 <= code_len <= 14:
                score += 10
            else:
                score += 2
        
        if invoice.invoice_number:
            num_len = len(invoice.invoice_number)
            if 7 <= num_len <= 10:
                score += 10
            else:
                score += 2
        
        if invoice.invoice_date:
            score += 10
        
        if invoice.buyer_name:
            score += 10
        
        if invoice.buyer_tax_id:
            tax_len = len(invoice.buyer_tax_id)
            if 15 <= tax_len <= 20:
                if invoice.buyer_tax_id[:2] in ['91', '92', '93']:
                    score += 15
                else:
                    score += 8
            else:
                score += 2
        
        if invoice.amount_total and invoice.amount_total > 0:
            score += 10
        
        if invoice.tax_total and invoice.tax_total > 0:
            score += 10
        
        if invoice.amount_total and invoice.tax_total:
            score += 5
        
        return score

    def process_directory(self, directory_path: str) -> List[InvoiceInfo]:
        if not os.path.exists(directory_path):
            raise ValueError(f"目录不存在: {directory_path}")
        
        pdf_files = []
        for root, dirs, files in os.walk(directory_path):
            for file in files:
                if file.lower().endswith('.pdf'):
                    pdf_files.append(os.path.join(root, file))
        
        if not pdf_files:
            click.echo(f"在目录 {directory_path} 中未找到PDF文件")
            return []
        
        click.echo(f"找到 {len(pdf_files)} 个PDF文件")
        
        invoices = []
        for pdf_path in pdf_files:
            invoice = self.process_single_file(pdf_path)
            if invoice:
                invoices.append(invoice)
        
        return invoices

    def export_results(self, invoices: List[InvoiceInfo], output_path: str, include_summary: bool = True) -> str:
        return self.excel_exporter.export(invoices, output_path)


@click.command()
@click.argument('input_dir', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('--output', '-o', default='invoice_results.xlsx', help='输出Excel文件路径')
@click.option('--use-gpu', '-g', is_flag=True, help='使用GPU进行OCR识别')
@click.option('--dpi', '-d', default=300, help='PDF转换图像的DPI (默认: 300)')
@click.option('--debug', is_flag=True, help='启用调试模式')
def main(input_dir: str, output: str, use_gpu: bool, dpi: int, debug: bool):
    click.echo("=" * 60)
    click.echo("增值税发票OCR识别工具")
    click.echo("=" * 60)
    
    tool = InvoiceOCRTool(use_gpu=use_gpu, dpi=dpi, debug=debug)
    
    click.echo(f"输入目录: {input_dir}")
    click.echo(f"输出文件: {output}")
    click.echo("-" * 60)
    
    invoices = tool.process_directory(input_dir)
    
    if not invoices:
        click.echo("没有成功处理任何发票")
        return
    
    click.echo("-" * 60)
    click.echo(f"成功处理 {len(invoices)} 个发票")
    
    output_path = tool.export_results(invoices, output)
    click.echo(f"结果已导出到: {output_path}")
    
    valid_count = sum(1 for inv in invoices if len(inv.validation_errors) == 0)
    click.echo(f"校验通过: {valid_count}/{len(invoices)}")
    
    click.echo("=" * 60)


if __name__ == '__main__':
    main()
