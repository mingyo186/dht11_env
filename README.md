# DHT11 Environmental Sensor — ROS2 Jazzy Driver (GPIO)

ROS2 Jazzy driver for the **DHT11** temperature and humidity sensor over a single GPIO pin.

## Features

- Publishes `sensor_msgs/Temperature` on `dht11/temperature`
- Publishes `sensor_msgs/RelativeHumidity` on `dht11/humidity`
- `fake_mode` for testing without hardware (random Gaussian data)
- BCM GPIO pin configurable (default: GPIO4)
- Runtime `publish_rate` change via `ros2 param set`
- Calibration and reset services

## Prerequisites

- ROS 2 Jazzy
- Python 3
- Real hardware only:
  - `adafruit-circuitpython-dht` (`pip install adafruit-circuitpython-dht`)
  - `libgpiod2` (`sudo apt install libgpiod2`)

## Installation

```bash
cd ~/ros2_ws
colcon build --packages-select dht11_env --symlink-install
source install/setup.bash
```

## Usage

### Launch (fake mode — default)

```bash
ros2 launch dht11_env dht11_launch.py
```

### Run node directly

```bash
ros2 run dht11_env dht11_node.py
```

### Real hardware (Raspberry Pi)

```bash
ros2 launch dht11_env dht11_launch.py \
  params_file:=path/to/your_params.yaml
```

Set `fake_mode: false` and `gpio_pin` in your YAML file.

### YAML parameter override

```bash
ros2 launch dht11_env dht11_launch.py \
  params_file:=/path/to/custom_params.yaml
```

### Verify output

```bash
ros2 topic echo /dht11/temperature
ros2 topic echo /dht11/humidity
```

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `fake_mode` | bool | `true` | Generate random data without hardware |
| `gpio_pin` | int | `4` | BCM GPIO pin number (2-27) |
| `publish_rate` | float | `1.0` | Publishing rate in Hz (DHT11 max ~1 Hz) |
| `frame_id` | string | `dht11_link` | TF frame ID |
| `temperature_variance` | float | `0.0` | Temperature variance (0 = unknown) |
| `humidity_variance` | float | `0.0` | Humidity variance (0 = unknown) |

## Services

| Service | Type | Description |
|---------|------|-------------|
| `dht11/calibrate` | `std_srvs/srv/Trigger` | Collect samples for 5 s, report averages |
| `dht11/reset` | `std_srvs/srv/Trigger` | Clear bias, reinitialize sensor |

## Package Structure

```
dht11_env/
├── CMakeLists.txt
├── package.xml
├── config/
│   └── dht11_params.yaml
├── launch/
│   └── dht11_launch.py
├── dht11_env/
│   ├── __init__.py
│   └── dht11_driver.py
├── nodes/
│   └── dht11_node.py
├── test/
│   └── test_dht11_node.py
├── .gitignore
├── LICENSE
├── CONTRIBUTING.md
└── README.md
```

## Test Results

Tested on Ubuntu 24.04 (WSL2) with `fake_mode: true`.

| Test Category | Test | Result |
|---|---|---|
| **Topics** | `dht11/temperature` publishes `sensor_msgs/Temperature` | PASS |
| **Topics** | `dht11/humidity` publishes `sensor_msgs/RelativeHumidity` | PASS |
| **Services** | `dht11/calibrate` returns `success=True` | PASS |
| **Services** | `dht11/reset` returns `success=True` | PASS |
| **Parameters** | `publish_rate` runtime change | PASS |
| **Shutdown** | Clean exit | PASS |
| **Linting** | pep257, flake8, copyright, xmllint | PASS |

## License

MIT
