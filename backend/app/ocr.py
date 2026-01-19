"""OCR text extraction from images using EasyOCR"""
import easyocr
import numpy as np
from PIL import Image
from pathlib import Path
from typing import Optional, Union
from .config import settings


class OCREngine:
    """EasyOCR wrapper for text extraction"""
    
    def __init__(self):
        self.reader: Optional[easyocr.Reader] = None
        self.languages = settings.OCR_LANGUAGES
        self.use_gpu = settings.OCR_GPU
    
    def load(self):
        """Lazy load OCR reader"""
        if self.reader is None:
            print(f"Loading EasyOCR model for languages: {self.languages}")
            self.reader = easyocr.Reader(
                self.languages,
                gpu=self.use_gpu,
                verbose=False
            )
            print("OCR model loaded successfully")
    
    def should_process_image(self, image_path: Union[str, Path]) -> bool:
        """
        Heuristic to determine if image likely contains text
        This saves processing time on images unlikely to have text
        
        Args:
            image_path: Path to image file
            
        Returns:
            True if image should be processed for OCR
        """
        # For now, we'll be conservative and process most images
        # You could add more sophisticated heuristics here, such as:
        # - File size (screenshots tend to be smaller)
        # - Image dimensions (text images are often landscape)
        # - Filename patterns (screenshot, scan, etc.)
        
        path_str = str(image_path).lower()
        
        # Always process these
        if any(keyword in path_str for keyword in ['screenshot', 'scan', 'document', 'text', 'meme']):
            return True
        
        # Skip very large files (likely photos without text)
        try:
            size = Path(image_path).stat().st_size
            if size > settings.MAX_IMAGE_SIZE:
                return False
        except:
            pass
        
        # For now, process all images (can be optimized later)
        return True
    
    def extract_text(self, image_path: Union[str, Path]) -> Optional[str]:
        """
        Extract text from image
        
        Args:
            image_path: Path to image file
            
        Returns:
            Extracted text or None if no text found
        """
        if not self.should_process_image(image_path):
            return None
        
        if self.reader is None:
            self.load()
        
        try:
            # Read image
            image = Image.open(image_path).convert("RGB")
            image_np = np.array(image)
            
            # Perform OCR
            results = self.reader.readtext(image_np, detail=0)
            
            # Combine all text with spaces
            if results:
                text = " ".join(results)
                return text.strip() if text.strip() else None
            
            return None
        except Exception as e:
            print(f"Error extracting text from {image_path}: {e}")
            return None
    
    def extract_text_with_confidence(self, image_path: Union[str, Path]) -> list[tuple[str, float]]:
        """
        Extract text with confidence scores
        
        Args:
            image_path: Path to image file
            
        Returns:
            List of (text, confidence) tuples
        """
        if not self.should_process_image(image_path):
            return []
        
        if self.reader is None:
            self.load()
        
        try:
            image = Image.open(image_path).convert("RGB")
            image_np = np.array(image)
            
            # Perform OCR with details
            results = self.reader.readtext(image_np, detail=1)
            
            # Extract text and confidence
            text_confidence = [(text, conf) for (bbox, text, conf) in results]
            return text_confidence
        except Exception as e:
            print(f"Error extracting text from {image_path}: {e}")
            return []


# Global OCR engine instance (lazy loaded)
ocr_engine = OCREngine()
