"""Check the PDF's published one-update numbers and repeated convergence."""
import math
import numpy as np
from estimator import update_one


def main():
    x = np.array([2.520, 1.260, 1.260 * math.tan(.484478), 1.260 * math.tan(-.375961)])
    P = np.diag([.126**2, .0252**2, .3**2, .3**2])
    x, P, info = update_one(x, P, .244979, 2, "start", .002)
    assert info["accepted"]
    assert abs(x[0] - 2.5215) < .0002, x
    assert abs(x[2] - .6303) < .0002, x
    assert abs(info["h"] - .257324) < .0001, info
    assert abs(info["d2"] - .0121) < .0002, info
    assert abs(math.sqrt(P[2, 2]) - .0334) < .0002
    print("Worked example K11-K24: PASS")
    print("state:", np.round(x, 6), "d2:", round(info["d2"], 5))
    exact = [("start", 2, .244979), ("start", 3, -.185348),
             ("halfway", 2, .484478), ("halfway", 3, -.375961)]
    x = np.array([2.520, 1.260, 1.260 * math.tan(.484478), 1.260 * math.tan(-.375961)])
    P = np.diag([.126**2, .0252**2, .3**2, .3**2])
    for _ in range(100):
        for where, tag, z in exact:
            x, P, _ = update_one(x, P, z, tag, where, .002)
    assert abs(x[0] - 2.424) < .004, x
    assert abs(abs(x[2]-x[3]) - 1.061) < .004, x
    print("100 passes: PASS", np.round(x, 4))


if __name__ == "__main__":
    main()
