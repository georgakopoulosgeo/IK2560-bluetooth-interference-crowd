# Project review: findings and open decisions

Reviewed on 2026-12-25: the code on `main` and the draft report (WIP-20261225).

`propagation.py` and `validation.py` are now written, so both scenarios run.
`plots.py` is still empty.

**The numbers below are preliminary:** one seed per density in scenario A, and one
run of scenario B with push strength 0.5. Final results need the full runs.

## Summary

| # | Issue | Where | Priority |
|---|---|---|---|
| 1 | No simulated density meets the 95 % capacity limit | Report 1.3, 3.4, 5.2 | **High: group decision** |
| 2 | Packet rate is for 2-DH5, but the model uses DH5 | Report 1.4, 3.3; `params.py`; README | **High: group decision** |
| 3 | The "safe side" argument about L_I is wrong | Report 3.3 | High |
| 4 | n = 1.4 together with body loss counts bodies twice | Report 3.2 | Medium |
| 5 | Minimum spacing: 0.35 m in the report, 0.4 m in the code | Report 4.2, Listing 3 | Medium |
| 6 | People can get stuck beside the exit | `crowd.py` | Medium |
| 7 | Scenario B has one run and an uncalibrated push strength | `scenario_b.py` | Medium |
| 8 | Scenario A and B curves are not measured the same way | `scenario_b.py`, `crowd.py` | Medium |
| 9 | Small mismatches between code, README and report | Several | Low |

## Main issues

### 1. No simulated density meets the capacity limit

The report defines capacity as the highest density where 95 % of links have
BER < 10⁻³. In scenario A, **0 % of links** meet this at every density:

| Density (per m²) | Mean BER | PER | Links with BER < 10⁻³ |
|---|---|---|---|
| 0.05 | 0.023 | 28 % | 0 % |
| 0.1 | 0.043 | 40 % | 0 % |
| 0.2 | 0.064 | 44 % | 0 % |
| 0.5 | 0.080 | 41 % | 0 % |
| 1 | 0.082 | 37 % | 0 % |
| 2 | 0.078 | 36 % | 0 % |
| 4 | 0.073 | 32 % | 0 % |
| 6 | 0.069 | 30 % | 0 % |

**Why:** each neighbour hits about 0.5 % of our packets (69 × 2 × 2.875 ms / 79).
A strong hit gives a BER of up to 0.5, so one unobstructed neighbour within about
7 m already gives a mean BER above 10⁻³. A separate estimate puts the limit below
0.001 persons/m², far below our range.

**Concept:** the 11 dB / 10⁻³ reference describes reception *at a given SIR*. We apply
the same 10⁻³ to an average over all hops, most of which have no interference. That is
a much stricter test.

**Suggestion:** report this as a result, and add a second limit based on PER. Its
threshold needs a source. We should not change the 55 dB own-link loss just to obtain
a capacity limit.

**Good news:** the BER peaks around 1 person/m² and then falls, because bodies block
more interference than the extra people add. This answers the question in Section 6.1.

### 2. Packet rate and packet type do not match

69 packets/s is the rate for 328 kbit/s of audio in **2-DH5** packets, but we simulate
**DH5**, which carries at most 339 bytes:

- 69 DH5 packets/s carry at most about 187 kbit/s, not 328 kbit/s.
- 328 kbit/s in DH5 needs about 121 packets/s, so L_I would be about 0.45, not 0.26.

**Options:** (a) keep 69 packets/s and describe the audio as a lower bit rate (at most
187 kbit/s), or (b) keep 328 kbit/s and use 121 packets/s, which makes the BER worse.
Option (a) needs no new code.

### 3. The "safe side" argument is wrong

Section 3.3 says L_I = 0.26 overestimates the interference, because the real airtime is
0.20. The code does not have this problem: L_I is only the chance of sending in a
6-slot frame, and each packet then lasts 2.875 ms. The simulated airtime is therefore
already 0.20, which is why the Howitt check matches.

The earbuds' replies are left out, so if anything we slightly **underestimate** the
interference. The text should say this instead. What does push our BER up is that any
partial overlap counts as interference over the whole packet.

### 4. n = 1.4 with body loss counts bodies twice

Humaid's n = 1.4 was fitted to measurements *in a crowd*, so it already includes the
effect of bodies. Adding our body loss on top counts them twice. For the second case,
use `loss_matrix(positions, path_loss_exp=1.4, bodies=False)`, or explain the choice.

Table 1 also cites [3] (Humaid) for n = 2, but Humaid's value is 1.4.

### 5. Minimum spacing

The report says 0.35 m "so that bodies do not overlap". Two bodies of radius 0.2 m only
avoid overlap from **0.4 m**, which is what `params.py` uses. Correct the report, in
Section 4.2 and Listing 3.

### 6. People can get stuck beside the exit

With push strength 1 or 2, one or two people never leave within 120 s. They stand still
about 0.5 m from the exit wall, at the edge of the opening (y = 5 m or 15 m). There, the
push from the wall exactly cancels their walking speed.

**Suggestion:** in `advance_platform`, aim slightly inside the opening instead of at its
edge, or use a push strength of about 0.5, where everyone left in our run.

### 7. Scenario B settings

| Push strength | 95 % out | Last person out | Most people closer than 0.4 m at once |
|---|---|---|---|
| 0 | 40 s | 81 s | 55 % |
| 0.25 | 40 s | 81 s | 22 % |
| 0.5 | 39 s | 82 s | 9 % |
| 1 | 39 s | not within 120 s | 5 % |
| 2 | 39 s | not within 120 s | 2 % |

- **Push strength:** 0.5 is a reasonable choice.
- **Evacuation time:** the last person out wanted to walk at only 0.56 m/s. This probably
  explains the "40 s" and "80 s" in the report's TODO. Reporting the 95 % time is more robust.
- **Repetitions:** the script does one run per call, while scenario A uses 20 seeds.
- **Noise:** a 0.1 s step holds only about 7 packets per link. Average over density bins;
  do not use the BER of one person in one step.
- **Walking speed:** the code gives each person their own speed (standard deviation
  0.26 m/s). The report only mentions the mean, 1.34 m/s.

### 8. Comparing scenarios A and B

The report plots scenario B on top of the scenario A curve, but they differ:

- Scenario A only measures the central quarter. Scenario B measures everyone, including
  people at the edges, who receive less interference.
- `local_density` counts the person themselves, which adds 0.08 persons/m². It also uses
  the full 2 m circle at the platform edges, where part of the circle is empty.

This probably contributes to the lower BER in scenario B: 0.069 at 1–2 persons/m², against
0.082 in scenario A at 1. Use `include_self=False`, and either leave out people near the
edges or mention the difference in the text.

### 9. Small mismatches

- **README:** it says 2-DH5 EDR packets, but the report and code use DH5. It also says the
  BER formula is in `propagation.py`, but it is in `simulation.py`.
- **`params.py`:** the traffic comment mentions 2-DH5 while the rest says DH5 (see issue 2).
- **`scenario_b.py`:** the file has no docstring, so `--help` shows no description.

## Validation results (for Section 5.1)

**Collision test (Howitt): passed.** Average of 5 runs of 10 s:

| Links | Simulated PER | Formula |
|---|---|---|
| 10 | 0.043 | 0.044 |
| 25 | 0.115 | 0.114 |
| 50 | 0.218 | 0.219 |
| 100 | 0.392 | 0.393 |
| 200 | 0.633 | 0.633 |

The report's 0.221 against 0.220 came from other runs. Its text should use one set of numbers.

**Crowded vs uncrowded (Humaid): plausible, not an exact match.** At 1 person/m² and
5–7 m, bodies lower the received power by 15 dB on average, close to Humaid's maximum of
16.5 dB. In denser crowds or at longer distances the drop reaches our 25 dB cap, which is
more than they measured. The report should mention this.

## To decide as a group

1. How do we present the missing capacity limit, and do we add a PER-based one? (issue 1)
2. Do we use a lower audio bit rate, or 121 packets/s? (issue 2)
3. Which push strength and how many seeds do we use for scenario B? (issue 7)

Settle issue 2 **before** the final runs, because it changes all BER results.
