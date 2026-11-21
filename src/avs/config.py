"""Runtime configuration for AVS.

Defaults live here; ``config/default.yaml`` (or a file passed with ``--config``)
overrides them section by section, and CLI flags override both.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields, is_dataclass, replace
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class PinConfig:
    """BCM pin numbers."""

    ultrasonic_trig: int = 27
    ultrasonic_echo: int = 23
    motor: int = 17


@dataclass(frozen=True)
class CameraConfig:
    width: int = 1280
    height: int = 720


@dataclass(frozen=True)
class NavigationConfig:
    # Vibrate only when an obstacle is at or closer than this distance.
    vibration_threshold_cm: float = 100.0
    # User counts as "facing" the free-space target when it is within this
    # fraction of the frame width from the frame centre.
    alignment_tolerance: float = 0.08


@dataclass(frozen=True)
class SpeechConfig:
    enabled: bool = True
    volume: int = 200
    speed: int = 180
    min_interval_s: float = 1.0
    every_n_frames: int = 15


@dataclass(frozen=True)
class Config:
    model_path: str = ""
    source: str = "usb0"
    confidence: float = 0.5
    display: bool = True
    pins: PinConfig = field(default_factory=PinConfig)
    camera: CameraConfig = field(default_factory=CameraConfig)
    navigation: NavigationConfig = field(default_factory=NavigationConfig)
    speech: SpeechConfig = field(default_factory=SpeechConfig)


DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "default.yaml"


def _merge(obj: Any, overrides: dict[str, Any]) -> Any:
    """Return a copy of dataclass ``obj`` with ``overrides`` applied recursively."""
    known = {f.name: f for f in fields(obj)}
    changes: dict[str, Any] = {}
    for key, value in overrides.items():
        if key not in known:
            raise ValueError(f"Unknown config key '{key}' for {type(obj).__name__}")
        current = getattr(obj, key)
        if is_dataclass(current):
            if not isinstance(value, dict):
                raise ValueError(f"Config section '{key}' must be a mapping")
            changes[key] = _merge(current, value)
        else:
            changes[key] = value
    return replace(obj, **changes)


def load_config(path: str | Path | None = None, **overrides: Any) -> Config:
    """Build a Config from defaults, an optional YAML file, then keyword overrides.

    Keyword overrides whose value is ``None`` are ignored, so unset CLI flags
    do not clobber values from the file.
    """
    config = Config()
    yaml_path = Path(path) if path else DEFAULT_CONFIG_PATH
    if yaml_path.exists():
        with open(yaml_path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        config = _merge(config, data)
    elif path:
        raise FileNotFoundError(f"Config file not found: {yaml_path}")

    cli = {k: v for k, v in overrides.items() if v is not None}
    return _merge(config, cli) if cli else config
