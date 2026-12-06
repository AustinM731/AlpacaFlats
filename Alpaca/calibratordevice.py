import pigpio
import subprocess
from log import logger

class CoverCalibratorDevice:
    """
    A device class for a cover calibrator, used in astronomical setups.
    """

    def __init__(self):
        self.connected = False
        self.calibrator_state = 1  # 0 for disabled, 1 for Off, 2 for CoolingDown, 3 for Ready, 4 for Unknown
        self.brightness = 0
        self.max_brightness = 100
        self.cover_state = 0  # 0 for absent, 1 for closed, 2 for moving, 3 for open, 4 for Unknown, 5 for Error
        self.pwm_pin = 12
        self.pwm_frequency = 1000  # Hardware PWM frequency in Hz (stable with pigpio; the LED panel is unaffected above this)
        self.pigpio_device = None

    def connect(self):
        """
        Connects to Flats Panel.
        """
        # pigpio needs its daemon running (sudo pigpiod, or systemctl enable pigpiod).
        # Hardware-timed PWM on GPIO 12 (PWM0) replaces RPi.GPIO's software PWM,
        # which jittered badly at high frequencies and made the panel flicker.
        self.pigpio_device = pigpio.pi()
        if not self.pigpio_device.connected:
            self.pigpio_device = None
            raise Exception(
                "Could not connect to the pigpio daemon. "
                "Start it with: sudo systemctl enable --now pigpiod"
            )
        self.pigpio_device.set_PWM_frequency(self.pwm_pin, self.pwm_frequency)
        self.pigpio_device.set_PWM_range(self.pwm_pin, 255)
        self.pigpio_device.set_PWM_dutycycle(self.pwm_pin, 0)  # Initialize PWM with 0% duty cycle
        self.connected = True

    def disconnect(self):
        """
        Disconnects from Flats Panel.
        """
        if self.connected:
            self.pigpio_device.set_PWM_dutycycle(self.pwm_pin, 0)
            self.pigpio_device.stop()
            self.pigpio_device = None
            self.connected = False

            restart_command = "sudo systemctl restart AlpacaFlats.service"
            try:
                subprocess.run(restart_command, shell=True, check=True)
                logger.info("Service restarted successfully.")
            except subprocess.CalledProcessError as e:
                logger.error(f"Failed to restart service: {e}")

    def turn_on(self, brightness):
        """
        Turns on the Flats Panel with the specified brightness level.
        """
        if self.connected:
            self.calibrator_state = 3
            self.brightness = brightness
            self.pigpio_device.set_PWM_dutycycle(
                self.pwm_pin, round(brightness * 255 / self.max_brightness)
            )
        else:
            raise Exception("Device not connected")

    def turn_off(self):
        """
        Turns off the Flats Panel.
        """
        if self.connected:
            self.brightness = 0
            self.calibrator_state = 1
            self.pigpio_device.set_PWM_dutycycle(self.pwm_pin, 0)
        else:
            raise Exception("Device not connected")

    def close_cover(self):
        """
        Closes the cover of the calibrator.
        """
        if self.connected:
            self.cover_state = 1
        else:
            raise Exception("Device not connected")

    def open_cover(self):
        """
        Opens the cover of the calibrator.
        """
        if self.connected:
            self.cover_state = 3
        else:
            raise Exception("Device not connected")

    def halt_cover(self):
        """
        Halts movement of the cover of the calibrator.
        """
        if self.connected:
            self.cover_state = 4
        else:
            raise Exception("Device not connected")

