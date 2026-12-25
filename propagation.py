"""
Loss between every pair of people (report, Section 3.2, Listing 1).

Loss from the phone of person j to the earbuds of person i:

    PL_ij = PL_0 + 10 n log10(d_ij) + L_body(k_ij)          (report, Eq. 2)

d_ij is the distance in metres (at least 1 m) and k_ij is the number of other
people standing on the straight line between j and i. The first body costs
10 dB and every further body 5 dB, up to 25 dB in total.
The own link (phone -> own earbuds) has a fixed loss instead.

The BER formula (Eq. 4) is in simulation.py.
"""

import numpy as np

import params as p


def body_loss(n_bodies):
    """Loss in dB of n_bodies people on the line: 0, 10, 15, 20, 25, 25, ..."""
    n_bodies = np.asarray(n_bodies)
    loss = p.BODY_LOSS_FIRST_DB + p.BODY_LOSS_EXTRA_DB * (n_bodies - 1)
    return np.where(n_bodies > 0, np.minimum(loss, p.BODY_LOSS_MAX_DB), 0.0)


def count_bodies(positions):
    """
    Number of people standing between every pair of people.

    positions : (N, 2) coordinates in metres
    Returns k, an (N, N) symmetric integer array with zeros on the diagonal.

    Person b blocks the line from i to j if
        A. b's body circle touches the line: distance from b to the line < BODY_RADIUS
        B. b stands between i and j, not behind one of them
    With v = position relative to i:
        distance from b to the line = |v_j x v_b| / d_ij      (cross product)
        position of b along the line = (v_j . v_b) / d_ij     (dot product)

    Testing every body against every line is slow (N^3). Seen from i, body b
    only covers the directions within arcsin(BODY_RADIUS / d_ib) of its own
    direction, so we sort the lines by direction and only test A and B on the
    lines in that range. The result is the same.
    """
    positions = np.asarray(positions, dtype=float)
    N = positions.shape[0]
    k = np.zeros((N, N), dtype=int)

    for i in range(N - 1):
        v = positions - positions[i]            # everyone, relative to person i
        d = np.hypot(v[:, 0], v[:, 1])
        angle = np.arctan2(v[:, 1], v[:, 0])

        # Lines i -> j, sorted by direction. j > i is enough: k[i, j] = k[j, i].
        # They are repeated one turn before and after, because -pi and pi are
        # the same direction.
        lines = i + 1 + np.argsort(angle[i + 1:])
        directions = np.concatenate([angle[lines] + turn for turn in (-2 * np.pi, 0, 2 * np.pi)])
        lines = np.tile(lines, 3)

        # Range of lines that each body can touch (1e-9: margin for rounding).
        # A body closer than BODY_RADIUS can touch every line on its side of i.
        half_width = np.arcsin(p.BODY_RADIUS / np.maximum(d, p.BODY_RADIUS)) + 1e-9
        first = np.searchsorted(directions, angle - half_width)
        n_lines = np.searchsorted(directions, angle + half_width) - first

        # All (line j, body b) pairs to test, as two long lists
        b = np.repeat(np.arange(N), n_lines)
        within = np.arange(b.size) - np.repeat(np.cumsum(n_lines) - n_lines, n_lines)
        j = lines[first[b] + within]

        # Conditions A and B, multiplied by d_ij to avoid dividing by it.
        # The two ends of the line are not bodies in between.
        cross = v[j, 0] * v[b, 1] - v[j, 1] * v[b, 0]
        dot = v[j, 0] * v[b, 0] + v[j, 1] * v[b, 1]
        d2 = v[j, 0]**2 + v[j, 1]**2
        blocks = (cross**2 < p.BODY_RADIUS**2 * d2) & (dot > 0) & (dot < d2) & (b != i) & (b != j)

        k[i] = np.bincount(j[blocks], minlength=N)

    return k + k.T


def loss_matrix(positions, path_loss_exp=p.PATH_LOSS_EXP, bodies=True):
    """
    Loss in dB between all people.

    positions     : (N, 2) coordinates in metres
    path_loss_exp : n in Eq. 2 (2.0, or 1.4 for the second case, Humaid)
    bodies        : False leaves out the body loss (crowd without bodies)

    Returns PL, an (N, N) array: PL[i, j] is the loss from the phone of person j
    (column) to the earbuds of person i (row). PL[i, i] is the own link.
    """
    positions = np.asarray(positions, dtype=float)
    delta = positions[:, None, :] - positions[None, :, :]
    d = np.maximum(np.hypot(delta[..., 0], delta[..., 1]), p.D0)

    PL = p.PL0_DB + 10 * path_loss_exp * np.log10(d / p.D0)
    if bodies:
        PL += body_loss(count_bodies(positions))
    np.fill_diagonal(PL, p.OWN_LINK_LOSS_DB)
    return PL


# Quick self-test: python propagation.py
# Small cases that can be checked by hand.
if __name__ == "__main__":
    # Seven people in a row, 1 m apart: person 0 -> person j has j-1 bodies in between
    row = np.column_stack((np.arange(7.0), np.zeros(7)))
    distance_loss = 40 + 20 * np.log10(np.arange(1, 7))
    expected = distance_loss + [0, 10, 15, 20, 25, 25]
    assert np.allclose(loss_matrix(row)[0, 1:], expected)
    assert np.allclose(loss_matrix(row, bodies=False)[0, 1:], distance_loss)
    print("Row of people: 0, 1, 2, ... bodies in between   OK")

    # One person next to a 4 m line: blocks at 0.19 m from it, not at 0.21 m,
    # and not when standing behind the receiver
    for x, y, blocked in ((2, 0.19, 1), (2, 0.21, 0), (4.5, 0.0, 0), (-0.5, 0.0, 0)):
        k = count_bodies([[0, 0], [4, 0], [x, y]])
        assert k[0, 1] == k[1, 0] == blocked
    print("Body on, beside and behind the line             OK")

    # Closer than 1 m counts as 1 m, and the own link is fixed
    PL = loss_matrix([[0, 0], [0.4, 0]])
    assert np.allclose(PL, [[55, 40], [40, 55]])
    print("Minimum distance and own link                   OK")
