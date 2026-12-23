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
├── plots.py           figures for the report
├── results/           saved runs
└── figures/           figures for the report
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
plots.py        BER vs crowd density
```

## Running

```bash
pip install -r requirements.txt
python validation.py     # check the model first
python scenario_a.py     # density sweep → results/
python scenario_b.py --repulsion-strength 0.5  # provisional example; tune this value
python plots.py          # figures → figures/
```
