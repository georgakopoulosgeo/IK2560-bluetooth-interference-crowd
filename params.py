# Bluetooth link and traffic (Howitt 2003, Bluetooth Core Specification)
T_SLOT = 625e-6           # [s]   slot length
TAU_P = 2.875e-3          # [s]   DH5 packet length on air (5 slots, one channel)
N_CHANNELS = 79           # [-]   Bluetooth Classic channels of 1 MHz
P_TX_DBM = 0.0            # [dBm] transmit power of every phone
PACKET_RATE = 69          # [packets/s] SBC audio (~328 kbit/s) in 2-DH5 packets
FRAME_SLOTS = 6           # [slots] one frame = DH5 packet (5 slots) + 1-slot reply
SIR_THRESHOLD_DB = 11.0   # [dB]  packet lost if SIR below this (Bluetooth spec, 0.1 % BER)
BER_LIMIT = 1e-3          # [-]   a link "works" if its mean BER is below this

# Derived values (computed, not chosen)
PACKET_SLOTS = TAU_P / T_SLOT                    
# 4.6 slots: packet length in slot units
LOADING_FACTOR = PACKET_RATE * FRAME_SLOTS * T_SLOT
# L_I = 69 * 6 * 625 us = 0.26: chance that a link sends in a given frame
# (Howitt's loading factor)

# Propagation (log-distance + body loss)
PL0_DB = 40.0             # [dB]  free-space path loss at 1 m, 2.44 GHz
D0 = 1.0                  # [m]   reference distance; shorter distances count as 1 m
PATH_LOSS_EXP = 2.0       # [-]   path-loss exponent n (second case: 1.4, Humaid)
BODY_RADIUS = 0.2         # [m]   body = circle of this radius around each person
BODY_LOSS_FIRST_DB = 10.0 # [dB]  first body on the line (body-shadowing study)
BODY_LOSS_EXTRA_DB = 5.0  # [dB]  every further body
BODY_LOSS_MAX_DB = 25.0   # [dB]  maximum body loss
OWN_LINK_LOSS_DB = 55.0   # [dB]  own phone -> own earbuds, around the user's body

# Scenarios and Monte Carlo
N_PEOPLE = 1000
DENSITIES = [0.05, 0.1, 0.2, 0.5, 1, 2, 4, 6]   # [persons/m^2] scenario A
MIN_SPACING = 0.35        # [m]   scenario A: no two people closer than this
N_SEEDS = 20              # Monte Carlo repetitions per setting
BASE_SEED = 2560          # all random seeds are derived from this number (see run_seed in simulation.py)
# Same seed -> same random draws -> exactly the same result. Every result file
# stores the seed it was made with, so any run can be repeated later.
SIM_TIME = 10.0           # [s]   simulated time per run (scenario A)
N_SLOTS = int(SIM_TIME / T_SLOT)                 # 16000 slots

PLATFORM = (50.0, 20.0)   # [m]   scenario B platform, length x width
EXIT_WIDTH = 10.0         # [m]   exit in the middle of one short side
DT = 0.1                  # [s]   scenario B: positions updated every 0.1 s (160 slots)
WALK_SPEED_MEAN = 1.34    # [m/s] desired walking speed (Weidmann 1993)
WALK_SPEED_STD = 0.26     # [m/s]
LOCAL_DENSITY_RADIUS = 2.0  # [m] local density = people within 2 m / (pi * 2^2)