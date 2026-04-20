from setuptools import setup, find_packages

setup(
    name="invoice-ocr",
    version="1.0.0",
    description="本地OCR增值税发票识别工具",
    author="Invoice OCR",
    packages=find_packages(),
    install_requires=[
        "paddlepaddle>=2.5.0",
        "paddleocr>=2.7.0",
        "opencv-python>=4.8.0",
        "Pillow>=10.0.0",
        "numpy>=1.24.0",
        "scipy>=1.11.0",
        "pdf2image>=1.16.0",
        "PyPDF2>=3.0.0",
        "pdfplumber>=0.10.0",
        "pandas>=2.0.0",
        "openpyxl>=3.1.0",
        "click>=8.1.0",
    ],
    entry_points={
        "console_scripts": [
            "invoice-ocr=invoice_ocr.main:main",
        ],
    },
    python_requires=">=3.8",
)
