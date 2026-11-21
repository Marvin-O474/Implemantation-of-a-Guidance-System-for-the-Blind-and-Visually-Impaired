"""Command-line entry point: ``python -m avs --model <path> --source <src>``."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from avs.config import Config, load_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="avs", description="AVS guidance system")
    parser.add_argument("--model", required=True,
                        help='Path to YOLO segmentation model (e.g. "models/best.pt")')
    parser.add_argument("--source", required=True,
                        help='"usb0", "picamera", a video file, an image file or an image folder')
    parser.add_argument("--thresh", type=float, default=None,
                        help="Minimum detection confidence (default from config: 0.5)")
    parser.add_argument("--config", default=None,
                        help="YAML config file (default: config/default.yaml)")
    parser.add_argument("--no-display", action="store_true",
                        help="Run headless without the OpenCV preview window")
    parser.add_argument("--no-speech", action="store_true", help="Disable text-to-speech")
    parser.add_argument("-v", "--verbose", action="store_true", help="Debug logging")
    return parser


def parse_config(argv: list[str] | None = None) -> Config:
    args = build_parser().parse_args(argv)

    if not Path(args.model).exists():
        sys.exit(f"ERROR: model file not found: {args.model}")

    overrides: dict = {
        "model_path": args.model,
        "source": args.source,
        "confidence": args.thresh,
        "display": False if args.no_display else None,
    }
    if args.no_speech:
        overrides["speech"] = {"enabled": False}

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    return load_config(args.config, **overrides)


def main(argv: list[str] | None = None) -> None:
    from avs.app import run  # deferred: imports ultralytics, which is slow

    run(parse_config(argv))
