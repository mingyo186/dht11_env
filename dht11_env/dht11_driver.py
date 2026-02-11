# Copyright 2025 The dht11_env Authors
#
# Use of this source code is governed by an MIT-style
# license that can be found in the LICENSE file or at
# https://opensource.org/licenses/MIT.
"""DHT11 GPIO Driver - Temperature and humidity sensor."""

import random


class FakeDHT11Driver:
    """Fake driver generating random temperature/humidity without GPIO hardware."""

    def __init__(self, **kwargs):
        """Initialize fake driver (no hardware needed)."""

    def read_all(self):
        """Return (temperature_c, humidity_pct)."""
        temperature = 25.0 + random.gauss(0.0, 1.0)
        humidity = 50.0 + random.gauss(0.0, 5.0)
        return temperature, humidity

    def close(self):
        """No-op close."""


class DHT11Driver:
    """GPIO driver for DHT11 using adafruit_dht library."""

    def __init__(self, gpio_pin: int = 4):
        """Initialize DHT11 driver on the given GPIO pin."""
        import adafruit_dht
        import board

        pin_map = {
            2: board.D2, 3: board.D3, 4: board.D4,
            5: board.D5, 6: board.D6, 7: board.D7,
            8: board.D8, 9: board.D9, 10: board.D10,
            11: board.D11, 12: board.D12, 13: board.D13,
            14: board.D14, 15: board.D15, 16: board.D16,
            17: board.D17, 18: board.D18, 19: board.D19,
            20: board.D20, 21: board.D21, 22: board.D22,
            23: board.D23, 24: board.D24, 25: board.D25,
            26: board.D26, 27: board.D27,
        }

        if gpio_pin not in pin_map:
            raise ValueError(f'Unsupported GPIO pin: {gpio_pin}')

        self._dht = adafruit_dht.DHT11(pin_map[gpio_pin], use_pulseio=False)

    def read_all(self):
        """Read temperature (C) and humidity (%RH) from DHT11."""
        temperature = self._dht.temperature
        humidity = self._dht.humidity

        if temperature is None or humidity is None:
            raise OSError('DHT11 returned None — read failed')

        return float(temperature), float(humidity)

    def close(self):
        """Release the GPIO resource."""
        self._dht.exit()
