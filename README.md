# Design Lab 2 & 3 — ROS 2 Robotic Arm

A ROS 2 project for modeling, visualizing, manually controlling, and performing basic kinematics and pick-and-place operations with a 4-DOF robotic arm. The hardware interface controls five servos (four arm joints and one gripper) using an ESP32 and PCA9685 PWM driver.

## Project overview

The repository currently includes:

- **Robot description:** Xacro/URDF model with four revolute joints and visual, collision, and inertial properties.
- **RViz visualization:** Robot State Publisher, Joint State Publisher GUI, and a custom RViz configuration.
- **Manual control GUI:** Tkinter sliders for the four arm joints, gripper open/close buttons, and a home-position command.
- **ROS 2 trajectory control:** A publisher that sends `trajectory_msgs/msg/JointTrajectory` messages.
- **Hardware communication:** A serial bridge that converts trajectory positions from radians to servo angles and sends CSV commands to the ESP32.
- **Microcontroller firmware:** ESP32 firmware for the PCA9685, including servo limits and gradual movement.
- **Kinematics:** Forward- and inverse-kinematics Python modules.
- **Pick and place:** A custom ROS 2 action interface and an action server that plans target joint positions using the IK helper.
- **MoveIt 2 configuration:** SRDF, kinematics, joint limits, controller configuration, and generated launch files.
- **Gazebo files:** Simulation world, controller configuration, and a simulation launch file are retained in the repository; the hardware workflow below does not depend on Gazebo.

> **Important model distinction:** The URDF and MoveIt arm group contain four joints (`joint1`–`joint4`). The physical gripper is a fifth servo, commanded separately as `joint5` by the manual-control GUI and hardware serial protocol. It is not a URDF joint.

## Repository structure

```text
.
├── Frimware/
│   └── Frimware.ino                 # ESP32 + PCA9685 firmware
├── bringup/
│   ├── config/                      # Controller, bridge, and pick/place configs
│   ├── launch/
│   │   ├── arm.launch.xml           # Hardware GUI + serial bridge
│   │   ├── display.launch.xml       # RViz robot visualization
│   │   ├── pick_and_place.launch.xml
│   │   └── sim.launch.xml           # Gazebo simulation (legacy setup)
│   └── world/
├── description/
│   ├── urdf/                        # Main robot Xacro and included files
│   └── rviz/
├── interfaces/
│   └── action/
│       └── PickAndPlace.action      # Custom pick-and-place action
├── media/
│   ├── gui.png
│   ├── rviz.png
│   ├── rqt.png
│   ├── tf_tree.png
│   └── *.mp4                        # Demonstration recordings
├── moveit_config/
│   ├── config/                      # SRDF and MoveIt configuration
│   └── launch/
├── my_pkg/
│   └── my_pkg/
│       ├── fk.py                    # Forward kinematics
│       ├── ik.py                    # Inverse kinematics
│       ├── gui.py                   # Tkinter control GUI
│       ├── publisher.py             # GUI trajectory publisher
│       ├── serial_bridge.py         # ROS 2 to ESP32 serial bridge
│       ├── trajectory_publisher.py  # One-shot trajectory test
│       ├── trajectory_test.py       # Simulated joint-state source
│       └── pick_and_place_server.py # Pick-and-place action server
└── commands.txt                     # Useful ROS 2 commands
```

## System architecture

### Manual hardware-control pipeline

The GUI publishes all five servo targets through the ROS 2 trajectory topic. The serial bridge subscribes to that topic, converts the joint positions into servo angles, and sends a CSV command over USB serial.

```mermaid
flowchart LR
    A["Tkinter GUI"] --> B["arm_publisher"]
    B --> C["/arm_controller/joint_trajectory"]
    C --> D["serial_bridge"]
    D --> E["USB Serial"]
    E --> F["ESP32"]
    F --> G["PCA9685"]
    G --> H["4 arm servos + gripper"]
```

### ROS 2 node graph

The GUI publisher and serial bridge communicate through `/arm_controller/joint_trajectory`.

![ROS 2 node graph](media/rqt.png)

## Robot model and visualization

The Xacro model is located at:

```text
description/urdf/main_robot.urdf.xacro
```

It includes four revolute joints:

| Joint | Role | URDF motion |
|---|---|---|
| `joint1` | Base rotation | Revolute |
| `joint2` | Shoulder | Revolute |
| `joint3` | Elbow | Revolute |
| `joint4` | Wrist | Revolute |

The model uses primitive geometry and includes visual, collision, and inertial descriptions for its links.

![Robot model in RViz](media/rviz.png)

### TF tree

![Robot TF tree](media/tf_tree.png)

### Start RViz

```bash
ros2 launch bringup display.launch.xml
```

This starts:

- `robot_state_publisher`
- `joint_state_publisher_gui`
- `rviz2`

The joint-state GUI is a visualization/testing tool. It is independent of the hardware-control GUI and does not read feedback from the physical servos.

## Manual control GUI

Launch the GUI and serial bridge together:

```bash
ros2 launch bringup arm.launch.xml
```

The Tkinter interface provides:

- Base, shoulder, elbow, and wrist sliders.
- Gripper OPEN and CLOSE buttons.
- An INITIAL POSITION command.

![Robotic arm control GUI](media/gui.png)

The four arm slider values are in degrees. The publisher converts them to radians before publishing a `JointTrajectory`. The gripper command is also represented in radians in the ROS message, then converted back to degrees by the serial bridge.

### ROS 2 topic

| Item | Value |
|---|---|
| Topic | `/arm_controller/joint_trajectory` |
| Message | `trajectory_msgs/msg/JointTrajectory` |
| Joint names | `joint1`, `joint2`, `joint3`, `joint4`, `joint5` |
| Units in ROS message | Radians |

## Hardware and communication

### Hardware

- ESP32 development board
- PCA9685 16-channel PWM servo driver (I2C address `0x40`)
- Five servo motors: base, shoulder, elbow, wrist, and gripper
- External regulated servo power supply
- USB connection between the ESP32 and ROS 2 computer

### PCA9685 channel mapping

| Servo | ROS command name | PCA9685 channel |
|---|---|---:|
| Base | `joint1` | 0 |
| Shoulder | `joint2` | 1 |
| Elbow | `joint3` | 2 |
| Wrist | `joint4` | 3 |
| Gripper | `joint5` | 4 |

The ESP32 uses GPIO 21 for SDA and GPIO 22 for SCL. The PCA9685 PWM frequency is set to 50 Hz. The firmware pulse range is configured as `SERVO_MIN = 110` and `SERVO_MAX = 500`.

**Power and wiring:** Power the servos from a suitable external supply, not from the ESP32 5 V pin. Connect the grounds of the ESP32, PCA9685, and servo supply together. Verify the voltage and current requirements of the actual servos before powering the system.

### ROS-to-servo angle conversion

For the four arm joints, the serial bridge converts radians to degrees and applies a 90-degree center offset:

```text
servo_angle = degrees(joint_position) + 90
```

The gripper position is converted directly from radians to degrees. The bridge clamps the resulting values before sending them.

| Servo | Bridge and firmware range |
|---|---:|
| Base | 0–120° |
| Shoulder | 60–165° |
| Elbow | 45–160° |
| Wrist | 0–140° |
| Gripper | 0–90° |

The firmware moves each servo toward its target in 1-degree steps at 20 ms intervals.

### Serial protocol

- Transport: USB serial
- Baud rate: 115200
- Format: comma-separated degrees, terminated by a newline

Example:

```text
90,90,90,90,0
```

Field order:

```text
base,shoulder,elbow,wrist,gripper
```

The serial device is currently hard-coded as `/dev/ttyUSB0` in `my_pkg/my_pkg/serial_bridge.py`. Change this value if the ESP32 appears under a different device path.

## Kinematics

The project includes two standalone Python modules:

- `my_pkg/my_pkg/fk.py`: calculates the end-effector Cartesian position from four joint angles.
- `my_pkg/my_pkg/ik.py`: calculates possible joint configurations for a target Cartesian position and includes a joint-limit check and solution-selection helper.

The kinematics scripts use radians for joint angles and metres for Cartesian dimensions. Their link dimensions are defined in the Python files; update them if the physical model dimensions change.

Run the standalone tests from the workspace after building and sourcing:

```bash
python3 src/my_pkg/my_pkg/fk.py
python3 src/my_pkg/my_pkg/ik.py
```

## Pick-and-place action

The `interfaces` package defines a custom action:

```text
interfaces/action/PickAndPlace.action
```

The goal contains a pick pose and a drop pose (`geometry_msgs/Pose`). The result reports success, and feedback reports the current distance and operation status.

The action server is implemented in:

```text
my_pkg/my_pkg/pick_and_place_server.py
```

It uses the IK helper to calculate arm joint positions and publishes trajectories to `/arm_controller/joint_trajectory`. It also subscribes to `/joint_states` to estimate the current end-effector position.

**Current limitation:** The pick-and-place server's gripper phases are simulated delays; they do not publish a `joint5` gripper command. The server's arm trajectories contain only the four modeled arm joints. The manual GUI is the current five-servo hardware-control path.

The `trajectory_test` node publishes simulated `/joint_states` values and can be used as a simple joint-state source for testing. It is not physical servo feedback.

## MoveIt 2

The `moveit_config` package contains the robot's SRDF and MoveIt configuration files, including the arm planning group, named states, kinematics settings, joint limits, and launch files.

The generated demo launch can be started with:

```bash
ros2 launch moveit_config demo.launch.py
```

This is the MoveIt demo configuration. It should not be confused with the ESP32 hardware-control pipeline; the demo does not by itself send commands to the physical servos.

## Build and dependencies

The repository contains these ROS 2 packages:

- `description`
- `bringup`
- `interfaces`
- `my_pkg`
- `moveit_config`

The project is intended for a ROS 2 environment with the required packages installed. The MoveIt demo requires MoveIt 2 packages. The Gazebo launch file is a separate simulation setup and may require adjustment for the ROS 2/Gazebo versions installed on your machine.

Install the Python and message dependencies used by the main hardware workflow:

```bash
sudo apt update
sudo apt install python3-tk python3-serial \
  ros-$ROS_DISTRO-rclpy \
  ros-$ROS_DISTRO-trajectory-msgs \
  ros-$ROS_DISTRO-sensor-msgs \
  ros-$ROS_DISTRO-geometry-msgs \
  ros-$ROS_DISTRO-rosidl-default-generators
```

Set `ROS_DISTRO` to your installed ROS 2 distribution (for example, `jazzy`).

### Clone and build

Create a workspace and clone the repository into `src`:

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
git clone https://github.com/mohamed1293128-sketch/Design-Lab-2-ROS2-Assignment.git

cd ~/ros2_ws
source /opt/ros/$ROS_DISTRO/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

After changing Python package entry points or adding files, rebuild the workspace and source it again.

## Running the project

### 1. Visualize the robot

```bash
ros2 launch bringup display.launch.xml
```

### 2. Run manual hardware control

Connect the ESP32 over USB, upload the firmware, then run:

```bash
ros2 launch bringup arm.launch.xml
```

If the serial port is not `/dev/ttyUSB0`, edit the port in `serial_bridge.py`. If access is denied, add your user to the `dialout` group and log out/in:

```bash
sudo usermod -aG dialout $USER
```

### 3. Run the MoveIt demo

Install the MoveIt 2 dependencies for your ROS 2 distribution, then run:

```bash
ros2 launch moveit_config demo.launch.py
```

### 4. Test a trajectory from the terminal

The following command publishes a four-joint trajectory:

```bash
ros2 topic pub --once /arm_controller/joint_trajectory \
  trajectory_msgs/msg/JointTrajectory \
  "{joint_names: [joint1, joint2, joint3, joint4], points: [{positions: [0.0, 0.5, -0.5, 0.0], time_from_start: {sec: 1}}]}"
```

This command is suitable for a compatible simulation/controller setup. The current serial bridge expects all five names (`joint1` through `joint5`) for hardware commands, so use the five-joint GUI command for the physical arm.

### 5. Pick-and-place action testing

The repository includes a pick-and-place launch file and example commands in `commands.txt`. The action server needs valid `/joint_states` before accepting a goal. For a test, start an appropriate simulation or joint-state source first.

The custom action can be inspected with:

```bash
ros2 interface show interfaces/action/PickAndPlace
```

## Current limitations and notes

- The URDF and MoveIt arm planning group model four joints; the physical gripper is a separate fifth servo.
- The manual GUI publishes five joint names and is the documented hardware-control interface.
- The serial bridge currently uses a fixed `/dev/ttyUSB0` port.
- There is no physical servo-position feedback path; `/joint_states` from `trajectory_test` is simulated.
- The pick-and-place action server currently simulates gripper open/close phases rather than commanding the physical gripper.
- The MoveIt demo is separate from the ESP32 hardware bridge.
- Gazebo-related files are included, but the simulation launch is not part of the hardware workflow and may need version-specific changes.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
