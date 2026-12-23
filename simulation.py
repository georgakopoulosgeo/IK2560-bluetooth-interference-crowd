"""
Slot-level Monte Carlo simulation of the Bluetooth links

Input : the loss matrix PL (from propagation.py) for fixed positions.
Output: mean BER and packet error rate (PER) of each measured link.

Time is counted in slots (625 us). Each link has its own random offset, so the links are NOT synchronised (Howitt). 
Time is cut into frames of 6 slots:
    - a DH5 packet (4.6 slots on air) 
    - followed by the earbuds' reply. 
A frame is the unit of time used in this simulation.
In each frame a link sends a packet with probability L_I, on a random channel.

Packet k of link j starts at: k * FRAME_SLOTS + offset[j] and lasts PACKET_SLOTS slots.

Two packets overlap in time if their start times are less than PACKET_SLOTS apart. 
Because a frame (6 slots) is longer than a packet (4.6 slots), a packet of link i in frame k can only overlap 
packets of another link in its frames k-1, k or k+1. 
That is why we only look at those three frames.
"""

import numpy as np
import params as p


def ber_fsk(sir):
    """
    BER of FSK for a linear SIR: BER = 1/2 exp(-SIR/2)
    """
    return 0.5 * np.exp(-sir / 2.0)


def run_seed(setting, run):
    """
    Seed of one Monte Carlo run.

    setting : index of the setting, e.g. the density index in scenario A (0..7)
    run     : repetition number (0 .. N_SEEDS-1)

    Every (setting, run) pair gets its own fixed seed, so all runs differ from
    each other but each one can be repeated exactly. Use it like this, once per run:
        seed = run_seed(d, r)
        rng = np.random.default_rng(seed)   # use this rng for placement AND simulate_slots
        ... save `seed` together with the results
    """
    return p.BASE_SEED + 1000 * setting + run


def simulate_slots(PL, n_slots, measured, rng):
    """
    Simulate n_slots of traffic for people standing still.

    PL       : (N, N) loss in dB from the phone of person j (column) to the earbuds of person i (row). PL[i, i] is the own link.
    n_slots  : how many slots to simulate (16000 = 10 s)
    measured : (N,) boolean array, True for people whose BER we record
    rng      : numpy random generator (np.random.default_rng(seed))

    Returns (ber, per), two (N,) arrays. Entries for people that are not measured, or that sent no packet, are NaN.
    """
    N = PL.shape[0]
    n_frames = n_slots // p.FRAME_SLOTS

    # 1. Received powers (fixed, because people do not move) 
    # Power from phone j at earbuds i, in mW. Working in mW lets us simply add up the interference of several phones.
    P_rx = 10 ** ((p.P_TX_DBM - PL) / 10)
    S = np.diag(P_rx)                                           # own signal of each link
    sir_threshold = 10 ** (p.SIR_THRESHOLD_DB / 10)

    # 2. Random draws for the whole run (Monte Carlo part) 
    offset = rng.uniform(0, p.FRAME_SLOTS, size=N)              # slot offset of each link. Vector of shape (N,). 
    sends = rng.random((n_frames, N)) < p.LOADING_FACTOR        # a boolean matrix of shape (n_frames, N).  sends[k, j] says whether link j sends a packet in frame k.
    channel = rng.integers(0, p.N_CHANNELS, size=(n_frames, N)) # an integer matrix of shape (n_frames, N). channel[k, j] is the hop channel (0–78) for that packet.
    # So packet k of link j starts at k * FRAME_SLOTS + offset[j] and uses channel channel[k, j], if sends[k, j] is true.


    # 3. Counters per link. Vectors of shape (N,), one entry per link
    ber_sum = np.zeros(N)       # sum of the BER of each packet. ber_sum[j]: the sum of the BER of every packet link j sent
    n_packets = np.zeros(N)     # packets sent. n_packets[j]: how many packets link j sent
    n_lost = np.zeros(N)        # packets with SIR below the threshold. n_lost[j]: how many of those packets fell below the SIR threshold

    # 4. Main loop: one frame at a time 
    for k in range(n_frames):
        # Victims: These are the measured links that send in frame k. If there are none, skip to the next frame.
        victims = np.where(measured & sends[k])[0]
        if victims.size == 0:
            continue
        # Note where and when each victim packet is
        start_time = k * p.FRAME_SLOTS + offset[victims]
        channel_position = channel[k, victims]

        # Possible interferers: every packet sent in frames k-1, k, k+1
        cand_link, cand_start_time, cand_channel_position = [], [], []
        for kk in (k - 1, k, k + 1):
            if 0 <= kk < n_frames:
                links = np.where(sends[kk])[0]
                cand_link.append(links)
                cand_start_time.append(kk * p.FRAME_SLOTS + offset[links])
                cand_channel_position.append(channel[kk, links])
        cand_link = np.concatenate(cand_link)
        cand_start_time = np.concatenate(cand_start_time)
        cand_channel_position = np.concatenate(cand_channel_position)

        # Table (victims x candidates): does this candidate disturb this victim?
        # A. same channel (same frequency)
        # B. overlapping in time
        # C. not the victim's own packet
        same_channel = channel_position[:, None] == cand_channel_position[None, :]
        overlap = np.abs(start_time[:, None] - cand_start_time[None, :]) < p.PACKET_SLOTS
        not_self = victims[:, None] != cand_link[None, :]
        hits = same_channel & overlap & not_self

        # Interference at each victim = sum of received powers of the hits
        I = np.sum(hits * P_rx[victims[:, None], cand_link[None, :]], axis=1)

        # SIR and BER (report, Eq. SIR and Eq. BER).
        # No interferer (I = 0) means no error: BER = 0 and the packet is fine.
        sir = np.divide(S[victims], I, out=np.full(victims.size, np.inf), where=I > 0)
        ber_sum[victims] += ber_fsk(sir)
        n_packets[victims] += 1
        n_lost[victims] += sir < sir_threshold

    # 5. Results per link ---
    with np.errstate(invalid="ignore", divide="ignore"):
        ber = ber_sum / n_packets
        per = n_lost / n_packets
    ber[~measured] = np.nan
    per[~measured] = np.nan
    return ber, per


# Quick self-test: python simulation.py
# All N people stand at the same point, so every co-channel overlap is a
# collision. The PER must match Howitt's formula
#   1 - (1 - lambda * 2 * tau_p / 79) ** (N - 1)
if __name__ == "__main__":
    seed = run_seed(0, 0)
    rng = np.random.default_rng(seed)
    N = 50
    PL = np.full((N, N), p.PL0_DB)              # strangers at 1 m: 40 dB
    np.fill_diagonal(PL, p.OWN_LINK_LOSS_DB)    # own link: 55 dB -> any hit is a loss
    measured = np.ones(N, dtype=bool)

    ber, per = simulate_slots(PL, p.N_SLOTS, measured, rng)

    q = p.PACKET_RATE * 2 * p.TAU_P / p.N_CHANNELS
    howitt = 1 - (1 - q) ** (N - 1)
    print(f"Loading factor L_I       = {p.LOADING_FACTOR:.3f}")
    print(f"Simulated PER (N = {N})  = {np.nanmean(per):.3f}")
    print(f"Howitt's formula         = {howitt:.3f}")

    # Reproducibility check: the same seed must give exactly the same result
    ber2, per2 = simulate_slots(PL, p.N_SLOTS, measured, np.random.default_rng(seed))
    print(f"Seed {seed} repeated, same result: {np.array_equal(per, per2)}")
