"""Propagation-model implementation notes for Scenario A and Scenario B.

TODO: implement ``loss_matrix(positions, d_min=..., n=...)``. It should return
an (N, N) array of path losses in dB, where entry [i, j] is the loss from
person j's phone to person i's earbuds. Use the report's model:

    r_ij = Euclidean distance between people i and j
    d_eff = max(r_ij, d_min)
    PL[i, j] = PL0 + 10*n*log10(d_eff / d0) + L_body(k_ij)

Keep the 1 m reference distance d0 separate from the configurable minimum
distance d_min. The report's base case uses d_min = 1 m; its Scenario A
sensitivity check also needs 0.4 m and 0.63 m. Count only other people's
body circles that intersect the segment between phone j and earbuds i, then
apply the report's body-loss rule. Set the diagonal [i, i] to the fixed
own-link loss instead of applying the inter-person path-loss formula.

Use the defaults in params.py so existing calls ``loss_matrix(positions)``
continue to work. Scenario A can pass alternate n and d_min values for its
sensitivity analysis.
"""
