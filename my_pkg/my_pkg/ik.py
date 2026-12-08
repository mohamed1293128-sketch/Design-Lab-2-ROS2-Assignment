import math

H = 0.071    # base
L1 = 0.10
L2 = 0.128
L3 = 0.07
LEE = 0.11   # gripper

def inverse_kinematics(x, y, z, phi=0.0, back=False):
    q1 = math.atan2(y, x)
    r = math.sqrt(x**2 + y**2)

    if back:                      # arm leans backward over the base
        q1 = math.atan2(-y, -x)
        r = -r

    z_rel = z - H - L1

    rw = r - LEE * math.sin(phi)
    zw = z_rel - LEE * math.cos(phi)

    D = (rw**2 + zw**2 - L2**2 - L3**2) / (2 * L2 * L3)

    if abs(D) > 1.0:
        return None

    solutions = []

    for sign in [1, -1]:
        q3 = math.atan2(sign * math.sqrt(1 - D**2), D)

        q2 = (
            math.atan2(rw, zw)
            - math.atan2(
                L3 * math.sin(q3),
                L2 + L3 * math.cos(q3)
            )
        )

        q4 = phi - q2 - q3

        solutions.append((q1, q2, q3, q4))

    return solutions

# joint limits in radians, taken from serial_bridge clamps
LIMITS = [
    (math.radians(-90), math.radians(30)),   # base
    (math.radians(-30), math.radians(75)),   # shoulder
    (math.radians(-45), math.radians(70)),   # elbow
    (math.radians(-90), math.radians(50)),   # wrist
]

def within_limits(sol):
    return all(lo <= q <= hi for q, (lo, hi) in zip(sol, LIMITS))

def pick_solution(x, y, z):
    # Return the first (q1..q4) inside the limits, or None
    for back in (False, True):
        for phi_deg in range(-90, 191, 5):    # try different gripper tilts
            sols = inverse_kinematics(x, y, z, math.radians(phi_deg), back)
            if sols is None:
                continue
            for sol in sols:
                if within_limits(sol):
                    return sol
    return None

if __name__ == "__main__":
    for target in [(0.15, 0.0, 0.42), (-0.146, 0.068, 0.369), (-0.146, -0.068, 0.369), (0.17, -0.08, 0.05), (0.1, 0.0, 0.2)]:
        sol = pick_solution(*target)
        print(target, None if sol is None else [round(math.degrees(q)) for q in sol])