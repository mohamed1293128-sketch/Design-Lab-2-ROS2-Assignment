import math
from fk import forward_kinematics
from ik import inverse_kinematics

q = (0.3, 0.4, 0.5, -0.2)           # radians
x, y, z = forward_kinematics(*q)
phi = q[1] + q[2] + q[3]            # gripper angle from vertical
print("FK:", x, y, z)

for sol in inverse_kinematics(x, y, z, phi):
    print([round(a, 3) for a in sol])