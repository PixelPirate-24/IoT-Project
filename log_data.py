"""Subscribe to motor/features and log to CSV.
Usage: python log_data.py --run-id 1 --level 0
"""
import argparse, csv, json, os, time
import paho.mqtt.client as mqtt

FIELDS = ["current_mean","current_std","current_hf","vib_rms","temp_c","volt"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", type=int, required=True)
    ap.add_argument("--level", type=int, required=True, choices=[0,1,2,3])
    ap.add_argument("--out", default="data/real_runs.csv")
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--topic", default="motor/features")
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    new = not os.path.exists(args.out)
    f = open(args.out, "a", newline="")
    w = csv.writer(f)
    if new:
        w.writerow(["run_id","level","t"] + FIELDS)
        f.flush()

    t0 = time.time(); n = 0
    
    def on_connect(c, u, flags, rc, properties=None):
        print("Connected to MQTT Broker! Listening for data...")
        c.subscribe(args.topic)
        
    def on_message(c, u, msg):
        nonlocal n
        try: d = json.loads(msg.payload)
        except Exception as e: print("bad json:", e); return
        t = round(time.time() - t0, 3)
        w.writerow([args.run_id, args.level, t] + [d.get(k, "") for k in FIELDS])
        f.flush(); n += 1
        if n % 10 == 0:
            print(f"{n:4d} rows  t={t:5.1f}s  rpm={d.get('rpm')}  I={d.get('current_mean')}  T={d.get('temp_c')}")

    # --- FIXED FOR PAHO-MQTT V2.0 ---
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, protocol=mqtt.MQTTv311)
    c.on_connect = on_connect
    c.on_message = on_message
    c.connect(args.host, 1883, 60)
    
    print(f"Logging run {args.run_id} level {args.level} -> {args.out}. Ctrl+C to stop.")
    try: c.loop_forever()
    except KeyboardInterrupt: pass
    finally:
        f.close(); print(f"\nSaved {n} rows.")

if __name__ == "__main__":
    main()