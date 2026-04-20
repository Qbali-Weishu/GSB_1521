import cv2
import numpy as np
import random
from typing import Tuple, Optional, List
import math


class ImagePreprocessor:
    def __init__(self, debug: bool = False):
        self.debug = debug

    def preprocess(self, image: np.ndarray) -> np.ndarray:
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        denoised = self._denoise(gray)
        
        deskewed = self._deskew_hough(denoised)
        
        enhanced = self._enhance(deskewed)
        
        binary = self._threshold(enhanced)
        
        return binary

    def _denoise(self, image: np.ndarray) -> np.ndarray:
        denoised = cv2.GaussianBlur(image, (3, 3), 0)
        
        denoised = cv2.fastNlMeansDenoising(denoised, None, 5, 7, 21)
        
        return denoised

    def _deskew_hough(self, image: np.ndarray) -> np.ndarray:
        angle = self._detect_skew_hough(image)
        
        if angle is None or abs(angle) < 0.3:
            return image
        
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

    def _detect_skew_hough(self, image: np.ndarray) -> Optional[float]:
        _, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        kernel = np.ones((3, 3), np.uint8)
        dilated = cv2.dilate(binary, kernel, iterations=1)
        
        edges = cv2.Canny(dilated, 50, 150, apertureSize=3)
        
        lines = cv2.HoughLinesP(
            edges, 
            rho=1, 
            theta=np.pi / 180, 
            threshold=100,
            minLineLength=100,
            maxLineGap=20
        )
        
        if lines is None or len(lines) == 0:
            return self._detect_skew_contour(image)
        
        angles = []
        
        for line in lines:
            x1, y1, x2, y2 = line[0]
            
            if x2 - x1 == 0:
                angle = 90.0
            else:
                angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
            
            if angle < -45:
                angle += 90
            elif angle > 45:
                angle -= 90
            
            if abs(angle) < 45:
                angles.append(angle)
        
        if len(angles) == 0:
            return self._detect_skew_contour(image)
        
        angles = np.array(angles)
        angles = angles[np.abs(angles) > 0.1]
        
        if len(angles) == 0:
            return 0.0
        
        hist, bin_edges = np.histogram(angles, bins=36, range=(-45, 45))
        max_bin_idx = np.argmax(hist)
        dominant_angle = (bin_edges[max_bin_idx] + bin_edges[max_bin_idx + 1]) / 2
        
        return -dominant_angle

    def _detect_skew_contour(self, image: np.ndarray) -> Optional[float]:
        _, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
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
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(image)
        
        enhanced = cv2.convertScaleAbs(enhanced, alpha=1.2, beta=0)
        
        return enhanced

    def _threshold(self, image: np.ndarray) -> np.ndarray:
        binary = cv2.adaptiveThreshold(
            image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 11, 2
        )
        
        _, otsu = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        combined = cv2.bitwise_and(binary, otsu)
        
        kernel = np.ones((1, 1), np.uint8)
        combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel)
        
        return combined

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
        
        if len(rotated.shape) == 3:
            row, col, ch = rotated.shape
            mean = 0
            var = random.randint(50, 150)
            sigma = var ** 0.5
            gauss = np.random.normal(mean, sigma, (row, col, ch))
            noisy = rotated + gauss
            noisy = np.clip(noisy, 0, 255).astype(np.uint8)
        else:
            row, col = rotated.shape
            mean = 0
            var = random.randint(50, 150)
            sigma = var ** 0.5
            gauss = np.random.normal(mean, sigma, (row, col))
            noisy = rotated + gauss
            noisy = np.clip(noisy, 0, 255).astype(np.uint8)
        
        blur_kernel = random.randint(3, 5)
        if blur_kernel % 2 == 0:
            blur_kernel += 1
        noisy = cv2.GaussianBlur(noisy, (blur_kernel, blur_kernel), 0)
        
        return noisy
