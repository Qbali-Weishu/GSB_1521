import os
import tempfile
from typing import List, Optional, Tuple
import numpy as np
from pdf2image import convert_from_path
import pdfplumber
from PIL import Image
import cv2


class PDFHandler:
    def __init__(self, dpi: int = 300):
        self.dpi = dpi

    def is_text_pdf(self, pdf_path: str) -> bool:
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text and len(text.strip()) > 50:
                        return True
        except:
            pass
        return False

    def extract_text_directly(self, pdf_path: str) -> Optional[str]:
        try:
            full_text = ""
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        full_text += text + "\n"
            return full_text if full_text.strip() else None
        except Exception as e:
            return None

    def pdf_to_images(self, pdf_path: str) -> List[np.ndarray]:
        images = []
        
        try:
            pages = convert_from_path(pdf_path, dpi=self.dpi)
            for page in pages:
                img_array = np.array(page)
                if len(img_array.shape) == 3:
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
                images.append(img_array)
        except Exception as e:
            try:
                with pdfplumber.open(pdf_path) as pdf:
                    for page in pdf.pages:
                        page_image = page.to_image(resolution=self.dpi)
                        img_array = np.array(page_image.original)
                        if len(img_array.shape) == 3:
                            img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
                        images.append(img_array)
            except Exception as e2:
                raise ValueError(f"无法处理PDF文件: {e}, {e2}")
        
        return images

    def extract_text_with_positions(self, pdf_path: str) -> List[dict]:
        text_blocks = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    words = page.extract_words()
                    for word in words:
                        text_blocks.append({
                            'text': word.get('text', ''),
                            'x': word.get('x0', 0),
                            'y': word.get('top', 0),
                            'width': word.get('x1', 0) - word.get('x0', 0),
                            'height': word.get('bottom', 0) - word.get('top', 0),
                            'page': page_num
                        })
        except:
            pass
        
        return text_blocks
