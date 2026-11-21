from pathlib import Path

import pytest

from avs.config import DEFAULT_CONFIG_PATH, load_config


def test_default_yaml_loads():
    assert DEFAULT_CONFIG_PATH.exists()
    config = load_config()
    assert config.pins.motor == 17
    assert config.navigation.vibration_threshold_cm == 100


def test_yaml_and_overrides(tmp_path: Path):
    path = tmp_path / "c.yaml"
    path.write_text("confidence: 0.3\npins:\n  ultrasonic_trig: 4\n", encoding="utf-8")
    config = load_config(path, model_path="m.pt", confidence=None, speech={"enabled": False})
    assert config.confidence == 0.3          # None override ignored
    assert config.pins.ultrasonic_trig == 4  # nested key from file
    assert config.pins.motor == 17           # untouched default kept
    assert config.model_path == "m.pt"
    assert config.speech.enabled is False


def test_unknown_key_rejected(tmp_path: Path):
    path = tmp_path / "c.yaml"
    path.write_text("pins:\n  motr: 5\n", encoding="utf-8")
    with pytest.raises(ValueError, match="motr"):
        load_config(path)


def test_missing_explicit_file_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "nope.yaml")
