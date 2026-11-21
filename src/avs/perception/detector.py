"""YOLO segmentation wrapper. The only module that imports ultralytics."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import numpy as np
from ultralytics import YOLO


@dataclass
class Detections:
    labels: list[str]
    # (N, h, w) boolean instance masks at model resolution, or None if nothing found.
    masks: np.ndarray | None
    inference_s: float
    _result: Any  # raw ultralytics Result, kept for plotting

    def annotated(self) -> np.ndarray:
        """Frame with boxes and masks drawn by ultralytics."""
        return self._result.plot()


class Detector:
    def __init__(self, model_path: str, confidence: float):
        self._model = YOLO(model_path, task="segment")
        self._confidence = confidence
        self.class_names: dict[int, str] = self._model.names

    def detect(self, frame: np.ndarray) -> Detections:
        start = time.perf_counter()
        result = self._model(frame, conf=self._confidence, verbose=False)[0]
        elapsed = time.perf_counter() - start

        labels: list[str] = []
        if result.boxes is not None and result.boxes.cls is not None:
            labels = [self.class_names[int(c)] for c in result.boxes.cls.tolist()]

        masks = None
        if result.masks is not None and result.masks.data is not None:
            masks = result.masks.data.cpu().numpy().astype(bool)

        return Detections(labels=labels, masks=masks, inference_s=elapsed, _result=result)
