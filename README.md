# Brush-failure health model (ready before the parts arrive)

1. `pip install -r requirements.txt`
2. `python generate_synthetic.py` makes SYNTHETIC test data (for testing the code only, never for results).
3. `python train.py` trains on `data/synthetic_runs.csv` and prints per-level detection and start-up false alarms.
4. `python live_scorer.py --replay data/synthetic_runs.csv --run 15` replays a run through the live scorer.

## When the real parts arrive
- ESP32 publishes JSON once per second to MQTT topic `motor/features` with keys:
  current_mean, current_std, current_hf, vib_rms, audio_hf, temp_c, rpm, volt
- Record each session: `python log_data.py --run-id N --level L --out data/real_runs.csv`
  (L = fault level 0 healthy .. 3 severe; use a new run-id every session)
- Record about 10-15 healthy runs (2-3 min each, include start-ups) and 4-5 runs per fault level.
- Train on real data: `python train.py --data data/real_runs.csv`
- Live: `python live_scorer.py --host localhost` (publishes to `motor/health`)
