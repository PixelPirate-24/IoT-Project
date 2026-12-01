"""Generate SYNTHETIC motor data so the ML pipeline can be built and tested
before the real parts arrive. Never use this data for your reported results."""
import numpy as np, pandas as pd

rng = np.random.default_rng(0)

def make_run(run_id, level, duration=180):
    t = np.arange(duration)
    rpm_ss = rng.uniform(3500, 4500)
    # start-up: rpm ramps up over 6 s, current surges then settles
    ramp = np.clip(t / 6.0, 0, 1)
    rpm = rpm_ss * ramp + rng.normal(0, 0.005 * rpm_ss, duration) * ramp
    surge = 3.5 * np.exp(-t / 2.0)
    base_i = 0.8 + 0.4 * (rpm_ss / 4500)
    current_mean = base_i + 0.05 * level + surge + rng.normal(0, 0.02, duration)
    startup = (t < 8).astype(float)
    current_std = 0.03 + 0.035 * level + 0.25 * startup * np.exp(-t / 3) + rng.normal(0, 0.005, duration)
    current_hf = 0.05 + 0.07 * level + 0.2 * startup * np.exp(-t / 3) + rng.normal(0, 0.01, duration)
    vib_rms = 0.10 + 0.05 * level + 0.15 * startup * np.exp(-t / 3) + rng.normal(0, 0.01, duration)
    audio_hf = 0.20 + 0.20 * level + 0.3 * startup * np.exp(-t / 3) + rng.normal(0, 0.03, duration)
    temp_c = 30 + (10 + 4 * level) * (1 - np.exp(-t / 120)) + rng.normal(0, 0.1, duration)
    volt = 12.0 - 0.1 * current_mean + rng.normal(0, 0.02, duration)
    return pd.DataFrame(dict(run_id=run_id, t=t, level=level, current_mean=current_mean,
        current_std=current_std, current_hf=current_hf, vib_rms=vib_rms,
        audio_hf=audio_hf, temp_c=temp_c, rpm=rpm, volt=volt))

runs, rid = [], 0
for level, n in [(0, 14), (1, 5), (2, 5), (3, 5)]:
    for _ in range(n):
        runs.append(make_run(rid, level)); rid += 1
pd.concat(runs).to_csv("data/synthetic_runs.csv", index=False)
print("wrote data/synthetic_runs.csv with", rid, "runs")
