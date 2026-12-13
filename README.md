# EVE_PRIME Nano Infrastructure

Network ID **23023** (axiom 101100111101111).  
Jeffrey L. Kimbal, spelled with one L.

## What exists

Working local stack:

- **Packet core** (`core/packet.py` + `firmware/packet.c`) — 29-byte telemetry, CRC-16/CCITT-FALSE, byte-compatible.
- **Recoverable mote registry** — 2,601 motes on 2 km grid over 100 × 100 km. SQLite backed.
- **Gateway ingestion** — CRC, unknown mote, replay/sequence, range, battery, tamper quarantine.
- **Storm estimator** — pressure-drop weighted location.
- **Two-gate ledger** — placeholder for train / unseen evaluation.
- **Local API** — `server.py` exposes `/health` and `/api/status`.
- **ADR / SF awareness** — airtime estimates, backoff counter tracking, SF12 logging.

## Fail-safe

Actuator enable remains **0**.  
Synthetic success does not enable power.  
No self-replication, open release, or weather control.

## Run (Termux / any Python 3)

```bash
git clone https://github.com/jeffkimbal5-design/eve-nano-infrastructure.git
cd eve-nano-infrastructure
python3 nano_infrastructure.py
python3 -m unittest tests.test_packet -v
python3 server.py
```

## Next physical gate

One bench mote with commercial sensors.  
Measure current, noise, drift, radio range, packet loss, recovery.  
Replace every assumed number with measured data, then re-run the ledger.
