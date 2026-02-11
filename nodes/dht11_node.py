#!/usr/bin/env python3
# Copyright 2025 The dht11_env Authors
#
# Use of this source code is governed by an MIT-style
# license that can be found in the LICENSE file or at
# https://opensource.org/licenses/MIT.
"""ROS2 node that reads DHT11 over GPIO and publishes temperature/humidity."""

import time

from dht11_env.dht11_driver import DHT11Driver, FakeDHT11Driver
from rcl_interfaces.msg import SetParametersResult
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import RelativeHumidity, Temperature
from std_srvs.srv import Trigger


class DHT11EnvNode(Node):
    """ROS2 node for DHT11 temperature and humidity sensor."""

    def __init__(self):
        """Initialize the DHT11 environmental sensor node."""
        super().__init__('dht11_env_node')

        # ── Declare parameters ────────────────────────────────────
        self.declare_parameter('fake_mode', True)
        self.declare_parameter('gpio_pin', 4)
        self.declare_parameter('publish_rate', 1.0)
        self.declare_parameter('frame_id', 'dht11_link')
        self.declare_parameter('temperature_variance', 0.0)
        self.declare_parameter('humidity_variance', 0.0)

        # ── Read parameters ───────────────────────────────────────
        self.fake_mode = self.get_parameter('fake_mode').value
        self.gpio_pin = self.get_parameter('gpio_pin').value
        rate = self.get_parameter('publish_rate').value
        self.frame_id = self.get_parameter('frame_id').value
        self.temp_var = self.get_parameter('temperature_variance').value
        self.hum_var = self.get_parameter('humidity_variance').value

        # ── Bias (set by calibration) ──────────────────────────────
        self.temp_bias = 0.0
        self.hum_bias = 0.0

        # ── Initialise driver ─────────────────────────────────────
        self._init_driver()

        # ── Publishers + timer ────────────────────────────────────
        self.pub_temp = self.create_publisher(
            Temperature, 'dht11/temperature', 10)
        self.pub_hum = self.create_publisher(
            RelativeHumidity, 'dht11/humidity', 10)
        self.timer = self.create_timer(1.0 / rate, self._timer_cb)
        self.get_logger().info(
            f'Publishing on "dht11/temperature", '
            f'"dht11/humidity" @ {rate} Hz')

        # ── Services ──────────────────────────────────────────────
        self.create_service(Trigger, 'dht11/calibrate', self._calibrate_cb)
        self.create_service(Trigger, 'dht11/reset', self._reset_cb)
        self.get_logger().info(
            'Services: "dht11/calibrate", "dht11/reset"')

        # ── Parameter change callback ─────────────────────────────
        self.add_on_set_parameters_callback(self._on_param_change)

    # ── Driver init helper ───────────────────────────────────────
    def _init_driver(self):
        """Initialize the DHT11 driver in fake or real mode."""
        if self.fake_mode:
            self.driver = FakeDHT11Driver()
            self.get_logger().info(
                'FAKE MODE enabled — generating random temp/humidity data')
        else:
            try:
                self.driver = DHT11Driver(self.gpio_pin)
                self.get_logger().info(
                    f'DHT11 initialised  GPIO={self.gpio_pin}')
            except Exception as e:
                self.get_logger().fatal(f'Failed to open DHT11: {e}')
                raise

    # ── Timer callback ───────────────────────────────────────────
    def _timer_cb(self):
        """Read sensor data and publish temperature and humidity."""
        try:
            temperature, humidity = self.driver.read_all()
        except OSError as e:
            self.get_logger().warn(
                f'DHT11 read error: {e}', throttle_duration_sec=5.0)
            return

        # Apply bias correction
        temperature -= self.temp_bias
        humidity -= self.hum_bias

        stamp = self.get_clock().now().to_msg()

        # ── Temperature (C) ──────────────────────────────────────
        temp_msg = Temperature()
        temp_msg.header.stamp = stamp
        temp_msg.header.frame_id = self.frame_id
        temp_msg.temperature = temperature
        temp_msg.variance = self.temp_var
        self.pub_temp.publish(temp_msg)

        # ── RelativeHumidity (%RH, 0.0-1.0) ─────────────────────
        hum_msg = RelativeHumidity()
        hum_msg.header.stamp = stamp
        hum_msg.header.frame_id = self.frame_id
        hum_msg.relative_humidity = humidity / 100.0
        hum_msg.variance = self.hum_var
        self.pub_hum.publish(hum_msg)

    # ── Service: /dht11/calibrate ────────────────────────────────
    def _calibrate_cb(self, request, response):
        """Handle calibrate service: collect samples to compute bias."""
        if self.fake_mode:
            response.success = True
            response.message = 'Calibration complete (fake)'
            self.get_logger().info(
                'Calibration requested in fake mode — skipped')
            return response

        self.get_logger().info(
            'Calibrating — collecting data for 5 seconds...')
        temp_samples = []
        hum_samples = []
        end_time = time.monotonic() + 5.0
        while time.monotonic() < end_time:
            try:
                t, h = self.driver.read_all()
                temp_samples.append(t)
                hum_samples.append(h)
            except OSError:
                pass
            time.sleep(2.0)

        if not temp_samples:
            response.success = False
            response.message = 'Calibration failed — no samples collected'
            return response

        n = len(temp_samples)
        self.temp_bias = 0.0
        self.hum_bias = 0.0

        response.success = True
        response.message = (
            f'Calibration complete — {n} samples, '
            f'avg_temp={sum(temp_samples) / n:.1f} C, '
            f'avg_hum={sum(hum_samples) / n:.1f} %RH')
        self.get_logger().info(response.message)
        return response

    # ── Service: /dht11/reset ────────────────────────────────────
    def _reset_cb(self, request, response):
        """Handle reset service: clear bias and reinitialize sensor."""
        self.temp_bias = 0.0
        self.hum_bias = 0.0
        self.driver.close()
        self._init_driver()

        response.success = True
        response.message = 'Sensor reset complete'
        self.get_logger().info(response.message)
        return response

    # ── Runtime parameter change ─────────────────────────────────
    def _on_param_change(self, params):
        """Handle runtime parameter changes such as publish_rate."""
        for param in params:
            if param.name == 'publish_rate':
                new_rate = param.value
                if new_rate <= 0.0:
                    return SetParametersResult(
                        successful=False,
                        reason='publish_rate must be > 0')
                self.timer.cancel()
                self.timer = self.create_timer(
                    1.0 / new_rate, self._timer_cb)
                self.get_logger().info(
                    f'publish_rate changed to {new_rate} Hz')
        return SetParametersResult(successful=True)


def main(args=None):
    """Entry point for the DHT11 environmental sensor node."""
    rclpy.init(args=args)
    node = DHT11EnvNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.driver.close()
        node.destroy_node()
        try:
            rclpy.shutdown()
        except Exception:
            pass


if __name__ == '__main__':
    main()
