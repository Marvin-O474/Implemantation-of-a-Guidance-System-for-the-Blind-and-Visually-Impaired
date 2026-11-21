"""Main loop: wires camera, detector, sensors, speech and motor together."""

from __future__ import annotations

import logging

import cv2
import numpy as np

from avs.camera import open_source
from avs.config import Config
from avs.hardware.gpio import load_gpio
from avs.hardware.haptic import VibrationMotor
from avs.hardware.ultrasonic import Ultrasonic
from avs.navigation.centroid import find_free_space_target
from avs.navigation.guidance import GuidanceDecision, decide
from avs.navigation.mask import build_obstacle_mask
from avs.perception.detector import Detector
from avs.speech.announcer import build_announcement
from avs.speech.tts import Speaker
from avs.ui import overlay

log = logging.getLogger(__name__)

WINDOW_TITLE = "AVS: detections | free space"


def _status_lines(fps: float, distance: float | None, speaking: bool,
                  decision: GuidanceDecision) -> list[tuple[str, overlay.Color]]:
    distance_text = "no echo" if distance is None else f"{int(distance)}cm"
    return [
        (f"Inference FPS: {int(fps)}", overlay.RED),
        (f"Distance to Closest Obstacle: {distance_text}", overlay.MAGENTA),
        (f"TTS: {'Speaking' if speaking else 'Ready'}", overlay.GREEN),
        (f"Motor: {'VIBRATING' if decision.vibrate else 'Off'}",
         overlay.RED if decision.vibrate else overlay.GREEN),
        (f"Alignment: {'ALIGNED' if decision.aligned else 'Off-Center'}",
         overlay.GREEN if decision.aligned else overlay.BLUE),
    ]


def run(config: Config) -> None:
    detector = Detector(config.model_path, config.confidence)
    source = open_source(config.source, config.camera)
    gpio = load_gpio()
    sensor = Ultrasonic(gpio, config.pins.ultrasonic_trig, config.pins.ultrasonic_echo)
    motor = VibrationMotor(gpio, config.pins.motor)
    speaker = Speaker(config.speech.volume, config.speech.speed, config.speech.min_interval_s)
    nav = config.navigation

    frame_count = 0
    try:
        while (frame := source.read()) is not None:
            frame_count += 1
            detections = detector.detect(frame)

            if config.speech.enabled and frame_count % config.speech.every_n_frames == 0:
                speaker.say(build_announcement(detections.labels))

            distance = sensor.measure_cm()
            obstacle_mask = build_obstacle_mask(detections.masks, frame.shape)
            target = find_free_space_target(obstacle_mask)
            decision = decide(target, frame.shape[1], distance,
                              nav.vibration_threshold_cm, nav.alignment_tolerance)
            motor.set(decision.vibrate)

            if config.display:
                annotated = detections.annotated()
                fps = 1 / detections.inference_s if detections.inference_s > 0 else 0.0
                overlay.draw_status(annotated, _status_lines(fps, distance,
                                                             speaker.is_speaking, decision))
                overlay.draw_guidance(annotated, target)
                cv2.imshow(WINDOW_TITLE, np.hstack([annotated, overlay.render_mask(obstacle_mask, target)]))
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    except KeyboardInterrupt:
        log.info("Interrupted")
    finally:
        motor.off()
        gpio.cleanup()
        source.close()
        if config.display:
            cv2.destroyAllWindows()
