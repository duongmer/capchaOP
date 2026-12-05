from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import numpy as np


class EngineResult:
    def __init__(self, text: str, confidence: float, processing_time: float,
                 engine_name: str, details: Optional[Dict[str, Any]] = None):
        self.text = text.strip()
        self.confidence = float(confidence)
        self.processing_time = float(processing_time)
        self.engine_name = engine_name
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "confidence": self.confidence,
            "processing_time": self.processing_time,
            "engine": self.engine_name,
            "details": self.details
        }

    def __repr__(self) -> str:
        return f"<EngineResult engine={self.engine_name} text='{self.text}' conf={self.confidence:.1f}% time={self.processing_time:.3f}s>"


class BaseOCREngine(ABC):
    def __init__(self, name: str):
        self.name = name
        self._is_ready = False

    @abstractmethod
    def initialize(self) -> bool:
        pass

    @abstractmethod
    def is_available(self) -> bool:
        pass

    @abstractmethod
    def recognize(self, image_np: np.ndarray, **kwargs) -> EngineResult:
        pass

    def get_info(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "available": self.is_available()
        }
