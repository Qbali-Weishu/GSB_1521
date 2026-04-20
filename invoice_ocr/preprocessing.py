import cv2
import numpy as np
from typing import Tuple, Optional


class ImagePreprocessor:
    def __init__(self, debug: bool = False):
        self.debug = debug

    def preprocess(self, image: np.ndarray) -> np.ndarray:
        processed = image.copy()
        
        if len(processed.shape) == 3:
            gray = cv2.cvtColor(processed, cv2.COLOR_BGR2GRAY)
        else:
            gray = processed

        denoised = self._denoise(gray)
        
        deskewed = self._deskew(denoised)
        
        enhanced = self._enhance(deskewed)
        
        thresholded = self._threshold(enhanced)
        
        return thresholded

    def _denoise(self, image: np.ndarray) -> np.ndarray:
        denoised = cv2.GaussianBlur(image, (3, 3), 0)
        
        denoised = cv2.fastNlMeansDenoising(denoised, None, 10, 7, 21)
        
        return denoised

    def _deskew(self, image: np.ndarray) -> np.ndarray:
        angle = self._detect_skew_angle(image)
        
        if abs(angle) > 0.5:
            (h, w) = image.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            
            cos = np.abs(M[0, 0])
            sin = np.abs(M[0, 1])
            new_w = int((h * sin) + (w * cos))
            new_h = int((h * cos) + (w * sin))
            
            M[0, 2] += (new_w / 2) - center[0]
            M[1, 2] += (new_h / 2) - center[1]
            
            rotated = cv2.warpAffine(
                image, M, (new_w, new_h),
                flags=cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(255, 255, 255)
            )
            return rotated
        
        return image

    def _detect_skew_angle(self, image: np.ndarray) -> float:
        gray = image.copy()
        
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        coords = np.column_stack(np.where(binary > 0))
        
        if len(coords) < 100:
            return 0.0
        
        angle = cv2.minAreaRect(coords)[-1]
        
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        
        return angle

    def _enhance(self, image: np.ndarray) -> np.ndarray:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(image)
        
        return enhanced

    def _threshold(self, image: np.ndarray) -> np.ndarray:
        _, binary = cv2.threshold(
            image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )
        
        kernel = np.ones((1, 1), np.uint8)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        
        return binary

    def add_skew_and_noise(self, image: np.ndarray, skew_angle: float = 15.0, noise_level: float = 0.05) -> np.ndarray:
        h, w = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, skew_angle, 1.0)
        
        cos = np.abs(M[0, 0])
        sin = np.abs(M[0, 1])
        new_w = int((h * sin) + (w * cos))
        new_h = int((h * cos) + (w * sin))
        
        M[0, 2] += (new_w / 2) - center[0]
        M[1, 2] += (new_h / 2) - center[1]
        
        rotated = cv2.warpAffine(
            image, M, (new_w, new_h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(255, 255, 255)
        )
        
        noise = rotated.copy()
        if len(noise.shape) == 3:
            row, col, ch = noise.shape
            mean = 0
            var = 100
            sigma = var ** 0.5
            gauss = np.random.normal(mean, sigma, (row, col, ch))
            gauss = gauss.reshape(row, col, ch)
            noisy = noise + gauss
            noisy = np.clip(noisy, 0, 255).astype(np.uint8)
        else:
            row, col = noise.shape
            mean = 0
            var = 100
            sigma = var ** 0.5
            gauss = np.random.normal(mean, sigma, (row, col))
            gauss = gauss.reshape(row, col)
            noisy = noise + gauss
            noisy = np.clip(noisy, 0, 255).astype(np.uint8)
        
        return noisy
