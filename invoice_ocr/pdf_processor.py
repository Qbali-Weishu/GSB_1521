import os
import tempfile
from typing import List, Optional, Tuple
import numpy as np
from pdf2image import convert_from_path
import pdfplumber
from PIL import Image
import cv2


class PDFProcessor:
    def __init__(self, dpi: int = 300):
        self.dpi = dpi

    def process_pdf(self, pdf_path: str) -> List[np.ndarray]:
        images = self._extract_images_from_pdf(pdf_path)
        
        if len(images) == 0:
            raise ValueError(f"无法从PDF中提取图像: {pdf_path}")
        
        return images

    def _extract_images_from_pdf(self, pdf_path: str) -> List[np.ndarray]:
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

    def is_text_pdf(self, pdf_path: str) -> bool:
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text and len(text.strip()) > 100:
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
