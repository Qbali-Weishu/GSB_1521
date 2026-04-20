import os
import sys
from typing import List, Optional
import click

from .pdf_processor import PDFProcessor
from .preprocessing import ImagePreprocessor
from .ocr_engine import OCREngine
from .invoice_parser import InvoiceParser, InvoiceInfo
from .validator import InvoiceValidator
from .excel_exporter import ExcelExporter


class InvoiceOCRTool:
    def __init__(self, use_gpu: bool = False, dpi: int = 300, debug: bool = False):
        self.use_gpu = use_gpu
        self.dpi = dpi
        self.debug = debug
        
        self.pdf_processor = PDFProcessor(dpi=dpi)
        self.preprocessor = ImagePreprocessor(debug=debug)
        self.ocr_engine: Optional[OCREngine] = None
        self.invoice_parser = InvoiceParser()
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
        click.echo(f"正在处理: {file_name}")
        
        try:
            if self.pdf_processor.is_text_pdf(pdf_path):
                text = self.pdf_processor.extract_text_directly(pdf_path)
                if text:
                    invoice = self.invoice_parser.parse_from_text(text, file_name=file_name)
                    self.validator.validate(invoice)
                    return invoice
            
            self._init_ocr()
            
            images = self.pdf_processor.process_pdf(pdf_path)
            
            if not images:
                click.echo(f"无法从PDF中提取图像: {file_name}")
                return None
            
            all_ocr_results = []
            for image in images:
                processed_image = self.preprocessor.preprocess(image)
                ocr_results = self.ocr_engine.recognize(processed_image)
                all_ocr_results.extend(ocr_results)
            
            invoice = self.invoice_parser.parse(all_ocr_results, file_name=file_name)
            self.validator.validate(invoice)
            
            return invoice
            
        except Exception as e:
            click.echo(f"处理文件 {file_name} 时出错: {e}")
            if self.debug:
                import traceback
                traceback.print_exc()
            return None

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
        if include_summary:
            return self.excel_exporter.export_summary(invoices, output_path)
        else:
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
    
    output_path = tool.export_results(invoices, output, include_summary=True)
    click.echo(f"结果已导出到: {output_path}")
    
    valid_count = sum(1 for inv in invoices if len(inv.validation_errors) == 0)
    click.echo(f"校验通过: {valid_count}/{len(invoices)}")
    
    click.echo("=" * 60)


if __name__ == '__main__':
    main()
