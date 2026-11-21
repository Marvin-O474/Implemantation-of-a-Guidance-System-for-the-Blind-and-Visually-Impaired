from __future__ import annotations

from typing import Protocol

import numpy as np


class FrameSource(Protocol):
    """Anything that yields BGR frames until it runs out."""

    def read(self) -> np.ndarray | None:
        """Return the next BGR frame, or ``None`` when the source is exhausted."""
        ...

    def close(self) -> None: ...
