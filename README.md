# IK2560 – Bluetooth interlink interference in crowds

A simulation of what happens to Bluetooth audio links (phone → earbuds) when many people
with headphones are packed together, for example when a train empties onto a platform.
Each of 1000 people has one link. All links hop independently over the 79 Bluetooth
channels and disturb each other when they land on the same channel at the same time.
We model the signal loss with a log-distance path-loss model plus a loss for every body
in the way, and compute the bit error rate (BER) of every link. The result is BER against
crowd density, and the highest density at which 95 % of links keep BER below 10⁻³.

## Layout

```
├── README.md
├── requirements.txt   numpy, matplotlib
├── params.py          all parameters, with their sources
├── crowd.py           placing people (scenario A), walking to the exit (scenario B), local density
├── propagation.py     path loss + body loss → loss matrix, BER formula
├── simulation.py      slot simulation: 2-DH5 EDR packets, hopping, slot offsets, q → BER per link
├── scenario_a.py      static crowd, densities 0.05–6 persons/m², 20 seeds
├── scenario_b.py      1000 people leave a 50 × 20 m platform through a 10 m exit
├── validation.py      Howitt collision check, crowded vs uncrowded (Humaid)
├── plots.py           the 7 figures for the report
├── results/           saved runs (one file per experiment, all seeds inside)
└── figures/           the 7 figures for the report
```

Traffic uses five-slot 2-DH5 EDR packets followed by one response slot. Assuming one packet-start opportunity per six-slot frame, the simulation parameter is q = 69 / (1600 / 6) ≈ 0.26. q is a model setting, not a Bluetooth protocol parameter; its value depends on defining one opportunity as a six-slot frame.

## Pipeline

```
crowd.py        positions of all people
   ↓
propagation.py  loss between every pair of people
   ↓
simulation.py   packets, collisions, SINR → BER per link
   ↓
scenario_a.py / scenario_b.py   repeat over densities, seeds and time
   ↓
plots.py        figures/
```

## Running

```bash
pip install -r requirements.txt
python validation.py     # check the model first
python scenario_a.py              # density sweep, with bodies
python scenario_a.py --no-bodies  # same sweep without body loss
python scenario_b.py --repulsion-strength 0.5  # provisional example; tune this value
python plots.py                   # all figures (python plots.py 3 4: only figures 3 and 4)
```

## Results and figures

Each experiment writes one file. All seeds are inside it, and the seeds used are saved with it.

| File | Written by | Used for |
|---|---|---|
| `results/validation.npz` | `validation.py` | figures 1, 2 |
| `results/scenario_a.npz` | `scenario_a.py` | figures 3, 4 |
| `results/scenario_a_nobodies.npz` | `scenario_a.py --no-bodies` | figure 3 |
| `results/scenario_b.npz` | `scenario_b.py` | figures 5, 6, 7 |

`plots.py` has one function per figure and overwrites its file in `figures/` on every run.

| Figure | File | Shows |
|---|---|---|
| 1 | `fig1_howitt_per.png` | simulated PER vs number of links, next to Howitt's formula |
| 2 | `fig2_body_drop.png` | drop in received power from bodies vs distance, Humaid's 16.5 dB as reference |
| 3 | `fig3_ber_vs_density.png` | mean and 95th-percentile BER vs density, with and without bodies, 95 % CI |
| 4 | `fig4_ber_cdf.png` | CDF of the BER per link for 4 densities |
| 5 | `fig5_b_ber_vs_local_density.png` | scenario B BER vs local density, over the scenario A curve |
| 6 | `fig6_b_ber_over_time.png` | BER and people remaining vs time |
| 7 | `fig7_b_ber_map.png` | positions on the platform coloured by BER, at two moments |
