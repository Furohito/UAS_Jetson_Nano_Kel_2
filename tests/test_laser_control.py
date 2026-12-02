import sys
import types
import unittest
from unittest.mock import MagicMock, patch

from src.laser.laser_control import LaserController


class TestLaserController(unittest.TestCase):

    def setUp(self):
        # Membuat simulasi Jetson.GPIO.
        self.mock_gpio = MagicMock()

        self.mock_gpio.BOARD = 10
        self.mock_gpio.OUT = 1
        self.mock_gpio.HIGH = 1
        self.mock_gpio.LOW = 0

        self.gpio_module = types.ModuleType("Jetson.GPIO")

        for name, value in vars(self.mock_gpio).items():
            setattr(self.gpio_module, name, value)

        self.gpio_module.setmode = self.mock_gpio.setmode
        self.gpio_module.setup = self.mock_gpio.setup
        self.gpio_module.output = self.mock_gpio.output
        self.gpio_module.cleanup = self.mock_gpio.cleanup
        self.gpio_module.BOARD = self.mock_gpio.BOARD
        self.gpio_module.OUT = self.mock_gpio.OUT
        self.gpio_module.HIGH = self.mock_gpio.HIGH
        self.gpio_module.LOW = self.mock_gpio.LOW

        self.jetson_module = types.ModuleType("Jetson")
        self.jetson_module.GPIO = self.gpio_module

        self.patcher = patch.dict(
            sys.modules,
            {
                "Jetson": self.jetson_module,
                "Jetson.GPIO": self.gpio_module
            }
        )
        self.patchers = self.patchers if hasattr(self, "patchers") else None
        self.patcher.start()

        self.controller = LaserController(laser_pin=15)

    def tearDown(self):
        self.patchers = None
        self.patcher.stop()

    def initialize_controller(self):
        self.controller.initialize()

    def test_initialization(self):
        self.initialize_controller()

        self.assertTrue(self.controller.initialized)
        self.assertFalse(self.controller.is_on)

        self.mock_gpio.setmode.assert_called_with(
            self.mock_gpio.BOARD
        )

    def test_laser_on_with_valid_target(self):
        self.initialize_controller()

        result = self.controller.laser_on(target_valid=True)

        self.assertTrue(result)
        self.assertTrue(self.controller.is_on)

        self.mock_gpio.output.assert_called_with(15, 1)

    def test_laser_rejected_without_valid_target(self):
        self.initialize_controller()

        result = self.controller.laser_on(target_valid=False)

        self.assertFalse(result)
        self.assertFalse(self.controller.is_on)

        self.mock_gpio.output.assert_not_called()

    def test_laser_off(self):
        self.initialize_controller()

        self.controller.laser_on(target_valid=True)
        self.controller.laser_off()

        self.assertFalse(self.controller.is_on)

        self.mock_gpio.output.assert_called_with(15, 0)

    def test_active_low_mode(self):
        controller = LaserController(
            laser_pin=15,
            active_high=False
        )

        with patch.object(controller, "initialize") as mocked_init:
            controller.GPIO = self.gpio_module
            controller.initialized = True

            result = controller.laser_on(target_valid=True)

        self.assertTrue(result)
        self.mock_gpio.output.assert_called_with(15, 0)

    def test_active_low_off(self):
        controller = LaserController(
            laser_pin=15,
            active_high=False
        )

        controller.GPIO = self.gpio_module
        controller.initialized = True

        controller.laser_off()

        self.mock_gpio.output.assert_called_with(15, 1)

    def test_cleanup(self):
        self.initialize_controller()

        self.controller.close()

        self.assertFalse(self.controller.initialized)
        self.assertFalse(self.controller.is_on)

        self.mock_gpio.cleanup.assert_called_with(15)

    def test_laser_requires_initialization(self):
        with self.assertRaises(RuntimeError):
            self.controller.laser_on(target_valid=True)


if __name__ == "__main__":
    unittest.main()
