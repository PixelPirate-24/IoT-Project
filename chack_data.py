"""Quick sanity check on recorded data before training.
Usage: python check_data.py --data data/real_runs.csv
"""
import argparse, pandas as pd
ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/real_runs.csv")
args = ap.parse_args()
df = pd.read_csv(args.data)
print(f"{len(df)} rows, {df.run_id.nunique()} runs, levels {sorted(df.level.unique())}\n")
g = df.groupby(["level","run_id"]).agg(
    n=("t","size"),
    dur_s=("t", lambda x: round(x.max()-x.min(),1)),
    I_mean=("current_mean","mean"),
    I_std=("current_std","mean"),
    I_hf=("current_hf","mean"),
    rpm_mean=("rpm","mean"),
    temp_mean=("temp_c","mean"),
    vib_mean=("vib_rms","mean"),
).round(3)
print(g.to_string())
print("\nAny NaN in key columns:")
print(df[["current_mean","current_std","current_hf","rpm","volt"]].isna().sum())