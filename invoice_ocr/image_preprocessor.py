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

        denoised = self._denoise_advanced(gray)
        
        deskewed = self._deskew_hough_improved(denoised)
        
        enhanced = self._enhance_advanced(deskewed)
        
        binary = self._threshold_advanced(enhanced)
        
        return binary

    def _denoise_advanced(self, image: np.ndarray) -> np.ndarray:
        denoised = cv2.medianBlur(image, 3)
        
        denoised = cv2.GaussianBlur(denoised, (3, 3), 0)
        
        denoised = cv2.fastNlMeansDenoising(denoised, None, 3, 5, 15)
        
        return denoised

    def _denoise(self, image: np.ndarray) -> np.ndarray:
        return self._denoise_advanced(image)

    def _deskew_hough_improved(self, image: np.ndarray) -> np.ndarray:
        angle = self._detect_skew_hough_improved(image)
        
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

    def _deskew_hough(self, image: np.ndarray) -> np.ndarray:
        return self._deskew_hough_improved(image)

    def _detect_skew_hough_improved(self, image: np.ndarray) -> Optional[float]:
        angles = []
        
        binary_adaptive = cv2.adaptiveThreshold(
            image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 21, 10
        )
        
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        dilated = cv2.dilate(binary_adaptive, kernel, iterations=1)
        
        edges = cv2.Canny(dilated, 50, 100, apertureSize=3)
        
        for threshold in [60, 80, 100]:
            for min_line_length in [60, 100]:
                lines = cv2.HoughLinesP(
                    edges, 
                    rho=1, 
                    theta=np.pi / 180, 
                    threshold=threshold,
                    minLineLength=min_line_length,
                    maxLineGap=30
                )
                
                if lines is not None and len(lines) > 0:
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
                        
                        if abs(angle) < 45 and abs(angle) > 0.05:
                            angles.append(angle)
        
        if len(angles) < 5:
            _, binary_otsu = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            dilated2 = cv2.dilate(binary_otsu, kernel, iterations=1)
            edges2 = cv2.Canny(dilated2, 50, 100, apertureSize=3)
            
            lines2 = cv2.HoughLinesP(
                edges2, 
                rho=1, 
                theta=np.pi / 180, 
                threshold=50,
                minLineLength=50,
                maxLineGap=30
            )
            
            if lines2 is not None and len(lines2) > 0:
                for line in lines2:
                    x1, y1, x2, y2 = line[0]
                    
                    if x2 - x1 == 0:
                        angle = 90.0
                    else:
                        angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
                    
                    if angle < -45:
                        angle += 90
                    elif angle > 45:
                        angle -= 90
                    
                    if abs(angle) < 45 and abs(angle) > 0.05:
                        angles.append(angle)
        
        if len(angles) == 0:
            return self._detect_skew_contour_improved(image)
        
        angles = np.array(angles)
        angles = angles[np.abs(angles) > 0.1]
        
        if len(angles) == 0:
            return 0.0
        
        hist, bin_edges = np.histogram(angles, bins=72, range=(-45, 45))
        max_bin_idx = np.argmax(hist)
        dominant_angle = (bin_edges[max_bin_idx] + bin_edges[max_bin_idx + 1]) / 2
        
        if hist[max_bin_idx] < 3:
            return self._detect_skew_contour_improved(image)
        
        return -dominant_angle

    def _detect_skew_hough(self, image: np.ndarray) -> Optional[float]:
        return self._detect_skew_hough_improved(image)

    def _detect_skew_contour_improved(self, image: np.ndarray) -> Optional[float]:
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

    def _detect_skew_contour(self, image: np.ndarray) -> Optional[float]:
        return self._detect_skew_contour_improved(image)

    def _enhance_advanced(self, image: np.ndarray) -> np.ndarray:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(image)
        
        laplacian = cv2.Laplacian(enhanced, cv2.CV_64F)
        enhanced = cv2.convertScaleAbs(enhanced - 0.3 * laplacian)
        
        enhanced = cv2.convertScaleAbs(enhanced, alpha=1.1, beta=5)
        
        return enhanced

    def _enhance(self, image: np.ndarray) -> np.ndarray:
        return self._enhance_advanced(image)

    def _threshold_advanced(self, image: np.ndarray) -> np.ndarray:
        binary_adaptive = cv2.adaptiveThreshold(
            image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 15, 8
        )
        
        _, binary_otsu = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        binary = cv2.bitwise_and(binary_adaptive, binary_otsu)
        
        kernel = np.ones((1, 1), np.uint8)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        
        return binary

    def _threshold(self, image: np.ndarray) -> np.ndarray:
        return self._threshold_advanced(image)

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
