from avs.hardware.gpio import FakeGPIO
from avs.hardware.haptic import VibrationMotor
from avs.hardware.ultrasonic import Ultrasonic


def test_motor_writes_only_on_change():
    gpio = FakeGPIO()
    writes = []
    gpio.output = lambda pin, value: writes.append((pin, value))
    motor = VibrationMotor(gpio, 17)
    motor.set(True)
    motor.set(True)
    motor.set(False)
    assert writes == [(17, 0), (17, 1), (17, 0)]


def test_ultrasonic_returns_none_without_echo():
    gpio = FakeGPIO()  # ECHO never goes high
    sensor = Ultrasonic(gpio, trig_pin=27, echo_pin=23, settle_s=0)
    assert sensor.measure_cm() is None
    assert gpio.directions == {27: gpio.OUT, 23: gpio.IN}
