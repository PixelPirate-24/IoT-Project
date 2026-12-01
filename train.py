"""Train Isolation Forest on healthy steady-state data, calibrate health index.
Usage: python train.py --data data/real_runs.csv --fault-anchor-level 2
"""
import argparse, json
import numpy as np, pandas as pd, joblib
from sklearn.ensemble import IsolationForest

# Removed "rpm"
BASE_FEATURES = ["current_mean", "current_std", "current_hf", "vib_rms", "temp_c", "volt"]

def steady_mask(df, startup_s=8.0):
    df = df.sort_values(["run_id", "t"]).copy()
    # Ignore the first 8 seconds (start-up surge) instead of using RPM
    ok = (df["t"] > startup_s)
    return ok

def pick_features(df, candidates):
    keep, dropped = [], []
    for k in candidates:
        if k not in df.columns: dropped.append((k, "missing")); continue
        v = pd.to_numeric(df[k], errors="coerce")
        if v.notna().sum() < 10: dropped.append((k, "too few valid")); continue
        if v.std(skipna=True) < 1e-6: dropped.append((k, "constant")); continue
        keep.append(k)
    return keep, dropped

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/real_runs.csv")
    ap.add_argument("--out", default="model.joblib")
    ap.add_argument("--fault-anchor-level", type=int, default=3)
    ap.add_argument("--threshold-watch", type=float, default=70.0)
    ap.add_argument("--threshold-maint", type=float, default=40.0)
    args = ap.parse_args()

    df = pd.read_csv(args.data)
    print(f"Loaded {len(df)} rows, {df.run_id.nunique()} runs, levels {sorted(df.level.unique())}")

    for k in BASE_FEATURES:
        if k in df.columns: df[k] = pd.to_numeric(df[k], errors="coerce")
    
    # FIXED: Removed "rpm" from the dropna subset
    df = df.dropna(subset=["run_id","t","level"])

    feats, dropped = pick_features(df, BASE_FEATURES)
    print("Features used:", feats)
    if dropped: print("Dropped:", dropped)

    df["steady"] = steady_mask(df)
    print(f"Steady rows: {int(df['steady'].sum())} / {len(df)}")

    healthy_runs = np.array(sorted(df.loc[df["level"]==0, "run_id"].unique()))
    if len(healthy_runs) < 2:
        raise SystemExit("Need at least 2 healthy runs (level 0).")
    rng = np.random.default_rng(0); rng.shuffle(healthy_runs)
    n_test = max(1, len(healthy_runs)//5)
    test_runs  = set(healthy_runs[:n_test])
    train_runs = set(healthy_runs[n_test:])
    print(f"Healthy runs: train={len(train_runs)}  test={len(test_runs)}")

    h_all   = df[(df["level"]==0) & df["steady"]]
    h_train = h_all[h_all["run_id"].isin(train_runs)]
    h_test  = h_all[h_all["run_id"].isin(test_runs)]

    model = IsolationForest(n_estimators=300, contamination=0.02, random_state=0)
    model.fit(h_train[feats].values)

    s_h = model.decision_function(h_train[feats].values)
    healthy_anchor = float(np.median(s_h))

    fault_rows = df[(df["level"]==args.fault_anchor_level) & df["steady"]]
    if len(fault_rows) >= 20:
        s_f = model.decision_function(fault_rows[feats].values)
        fault_anchor = float(np.median(s_f))
    else:
        fault_anchor = float(np.percentile(s_h, 2))
        print("Not enough fault rows for anchor; using 2nd percentile of healthy.")

    if abs(healthy_anchor - fault_anchor) < 1e-9:
        raise SystemExit("Calibration anchors identical — check data or fault level.")

    def to_health(scores):
        return np.clip(100.0*(scores - fault_anchor)/(healthy_anchor - fault_anchor), 0, 100)

    print("\nPer level (steady rows):")
    for lv in sorted(df["level"].unique()):
        rows = df[(df["level"]==lv) & df["steady"]]
        if not len(rows): continue
        h = to_health(model.decision_function(rows[feats].values))
        print(f"  Level {lv}: n={len(rows):4d}  mean={h.mean():5.1f}  "
              f"flagged<{args.threshold_watch:.0f}={100*(h<args.threshold_watch).mean():5.1f}%  "
              f"min={h.min():.1f}  max={h.max():.1f}")

    if len(h_test):
        h = to_health(model.decision_function(h_test[feats].values))
        fa = 100*(h < args.threshold_watch).mean()
        # false alarms without state filter on all healthy test rows
        h_no_filter = df[(df["level"]==0) & (df["run_id"].isin(test_runs))]
        h2 = to_health(model.decision_function(h_no_filter[feats].values))
        fa2 = 100*(h2 < args.threshold_watch).mean()
        print(f"\nHealthy-test false alarm: {fa:.1f}% with state filter, {fa2:.1f}% without")

    bundle = {
        "model": model, "features": feats, "dropped": dropped,
        "healthy_anchor": healthy_anchor, "fault_anchor": fault_anchor,
        "thresholds": {"watch": args.threshold_watch, "maintenance": args.threshold_maint},
    }
    joblib.dump(bundle, args.out)
    print(f"\nSaved {args.out}")
    with open(args.out + ".json", "w") as f:
        json.dump({k:v for k,v in bundle.items() if k!="model"}, f, indent=2, default=str)

if __name__ == "__main__":
    main()