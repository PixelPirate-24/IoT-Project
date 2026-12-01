"""Live scorer."""
import argparse, json, time, collections
import numpy as np, pandas as pd, joblib

def steady(prev, cur, min_current=-1.0):
    if cur.get("current_mean", 0) < min_current: return False
    return True

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="model.joblib")
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--topic", default="motor/features")
    ap.add_argument("--replay", default=None)
    ap.add_argument("--run", type=int, default=None)
    ap.add_argument("--smooth", type=int, default=5)
    args = ap.parse_args()

    b = joblib.load(args.model)
    model, feats = b["model"], b["features"]
    h_a, f_a = b["healthy_anchor"], b["fault_anchor"]
    watch, maint = b["thresholds"]["watch"], b["thresholds"]["maintenance"]

    def to_health(s):
        return float(np.clip(100.0*(s - f_a)/(h_a - f_a), 0, 100))

    hist  = collections.deque(maxlen=args.smooth)
    hist_t = collections.deque(maxlen=args.smooth)
    prev = {"v": None}

    def process(raw, t):
        try: d = json.loads(raw)
        except: return
        if not steady(prev["v"], d):
            print(f"t={t:5.1f}  I={d.get('current_mean',0):5.2f}  not steady/off — skipped")
            prev["v"] = d
            return
        prev["v"] = d
        x = np.array([[float(d.get(k, 0.0)) for k in feats]])
        h = to_health(model.decision_function(x)[0])
        hist.append(h); hist_t.append(t)
        h_s = float(np.mean(hist))
        state = "Healthy" if h_s >= watch else ("Watch" if h_s >= maint else "Maintenance due")
        est = None
        if len(hist) >= 3 and h_s > maint:
            ts, hs = np.array(hist_t), np.array(hist)
            if ts[-1] - ts[0] > 1:
                slope = np.polyfit(ts, hs, 1)[0]
                if slope < -1e-3:
                    est = (h_s - maint) / (-slope)
        print(f"t={t:5.1f}  I={d.get('current_mean',0):5.2f}  "
              f"health={h_s:5.1f}  state={state:16s}  "
              f"est_s={est if est is None else round(est,1)}")

    if args.replay:
        df = pd.read_csv(args.replay)
        if args.run is not None: df = df[df.run_id == args.run]
        print(f"Replaying {len(df)} rows")
        for _, row in df.iterrows():
            msg = json.dumps({k: row[k] for k in row.index if k not in ("run_id","level","t")})
            process(msg, float(row["t"])); time.sleep(0.02)
        return

    import paho.mqtt.client as mqtt
    t0 = time.time()
    def on_connect(c, u, flags, rc, properties=None): 
        print("connected", rc); c.subscribe(args.topic)
    def on_message(c, u, m): process(m.payload.decode(), time.time() - t0)
    
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, protocol=mqtt.MQTTv311)
    c.on_connect = on_connect
    c.on_message = on_message
    c.connect(args.host, 1883, 60)
    print(f"Listening on {args.topic}. Ctrl+C to stop.")
    c.loop_forever()

if __name__ == "__main__":
    main()