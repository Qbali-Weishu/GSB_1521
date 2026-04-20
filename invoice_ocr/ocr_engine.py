import os
from typing import List, Tuple, Optional, Dict, Any
import numpy as np
import cv2


class OCREngine:
    def __init__(self, use_gpu: bool = False, lang: str = "ch"):
        self.use_gpu = use_gpu
        self.lang = lang
        self._ocr = None
        self._init_ocr()

    def _init_ocr(self):
        try:
            from paddleocr import PaddleOCR
            
            os.environ['FLAGS_use_mkldnn'] = '1'
            
            self._ocr = PaddleOCR(
                use_angle_cls=True,
                lang=self.lang,
                use_gpu=self.use_gpu,
                show_log=False,
                det_model_dir=None,
                rec_model_dir=None,
                cls_model_dir=None,
            )
        except ImportError:
            raise ImportError(
                "PaddleOCR 未安装。请运行: pip install paddlepaddle paddleocr"
            )

    def recognize(self, image: np.ndarray) -> List[Dict[str, Any]]:
        if self._ocr is None:
            raise RuntimeError("OCR引擎未初始化")
        
        result = self._ocr.ocr(image, cls=True)
        
        recognized_texts = []
        
        if result and result[0]:
            for line in result[0]:
                if line is None:
                    continue
                    
                box = line[0]
                text_info = line[1]
                
                if text_info is None:
                    continue
                    
                text, confidence = text_info
                
                recognized_texts.append({
                    'text': text,
                    'confidence': confidence,
                    'box': box,
                    'x': box[0][0],
                    'y': box[0][1],
                    'width': box[2][0] - box[0][0],
                    'height': box[2][1] - box[0][1]
                })
        
        recognized_texts.sort(key=lambda x: (x['y'], x['x']))
        
        return recognized_texts

    def recognize_full_text(self, image: np.ndarray) -> str:
        results = self.recognize(image)
        return "\n".join([r['text'] for r in results])

    def batch_recognize(self, images: List[np.ndarray]) -> List[List[Dict[str, Any]]]:
        all_results = []
        for image in images:
            results = self.recognize(image)
            all_results.append(results)
        return all_results
