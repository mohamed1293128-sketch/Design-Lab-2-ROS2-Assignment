import math

#Lab 3 arm dimensions (metres)
H = 0.071    # base
L1 = 0.10
L2 = 0.128
L3 = 0.07
LEE = 0.11   # gripper

def forward_kinematics(q1, q2, q3, q4):
    #Input: joint angles in radians.
    #Output: end-effector position (x, y, z) in metres.

    a2 = q2
    a3 = q2 + q3
    a4 = q2 + q3 + q4

    r = (
        L2 * math.sin(a2)
        + L3 * math.sin(a3)
        + LEE * math.sin(a4)
    )

    x = r * math.cos(q1)
    y = r * math.sin(q1)

    z = (
        H + L1
        + L2 * math.cos(a2)
        + L3 * math.cos(a3)
        + LEE * math.cos(a4)
    )

    return x, y, z


if __name__ == "__main__":
    # Test with all joints at zero
    position = forward_kinematics(0.0, 0.0, 0.0, 0.0)

    print("End-effector position:")
    print(f"x = {position[0]:.3f} m")
    print(f"y = {position[1]:.3f} m")
    print(f"z = {position[2]:.3f} m")