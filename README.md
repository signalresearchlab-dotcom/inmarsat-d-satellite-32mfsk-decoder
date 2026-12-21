# Inmarsat-D / D+ (1537.996 MHz) L-Band Satellite 32-MFSK Demodulator & State-Machine Forensics

An end-to-end **Satellite Signal Intelligence (SIGINT)** and **32-MFSK physical-layer & algebraic protocol reverse-engineering** pipeline in **Python & NumPy**, decoding live geostationary L-Band downlink telemetry (`1537.996063 MHz`, `48 kSPS` complex IQ) with **100% symbol accounting (`231 / 231` symbols)** and **`0 / 80` bit-error tail reconstruction across all six 160-bit frames**.

## Reverse-Engineered Architecture & Key Findings

1. **RF & 32-MFSK Physical Layer:**
   * **CFO & Baseband Centering:** Removed `+85.38 Hz` baseband offset (`1.54 Hz` residual spectral centroid, `1,016.6 Hz` 99% occupied bandwidth).
   * **32-MFSK Tone Comb & Baud Rate:** Locked `30 / 32` active orthogonal channels spanning `-260 Hz` to `+360 Hz` with exact **`20.0 Hz` tone spacing** (`1.10 Hz` grid residual $\sigma$) and **`4.0 sym/s` (`250 ms` dwell, `20 bps` raw rate)** at **`33.25 dB` median per-tone SNR**.

2. **160-Bit Frame Partition (`32 MFSK-32 Symbols × 5 Bits`):**
   * **Header (`bits 0..79`, symbols `s00..s15`):** Carries invariant sync markers (`s00 = 0x10`, `s05 = 0x15`, `s06 = 0x0E`, `s13 = 0x17`, `B03 = 0xD5`, `B08 = 0x5C`) alongside the state/mode/counter kernel (`b[5], b[8], b[10], b[11], b[12], b[48]`).
   * **Deterministic Tail Expansion (`bits 80..159`, symbols `s16..s31`):** Verified $\text{rank}(dH) = \text{rank}(dT) = \text{rank}([dH, dT]) = 3$ over $\text{GF}(2)$, confirming the 80-bit tail adds zero independent rank beyond the header and evaluates cleanly via a minimal-weight affine function of `[5, 8, 11, 48]` with **`0 / 80` bit errors** across all six full frame windows (`slots 10..201`).

3. **Two-Phase Satellite State Machine:**
   * **Active Phase (`slots 10..105`, `F0..F2`):** `b[5] = 0`, `b[10] = 1` while counter/toggle bits (`b[8], b[11], b[12], b[48]`) step frame-to-frame (`B05: 0x02 → 0x06 → 0x0A`) and drive `57` varying tail bits.
   * **Locked Idle / Beacon Phase (`slot 106` onward, `F3..F5` & `slots 202..230`):** Mode latch transitions `b[5]: 0 → 1` (`B00: 0x80 → 0x84`) and `b[10]: 1 → 0`, freezing all 160 bits into a stationary broadcast frame (`8404 cad5 df40 51d9 5c60 71e9 50e5 754b 2388 a5a1`) with `0 / 32` symbol diffs across `F3, F4, F5` and `29 / 29` exact symbol matches in `slots 202..230`.

## L-Band Satellite 32-MFSK Demodulation & Frame Dashboard
![Inmarsat-D 32-MFSK Dashboard](results/inmarsat_d_32mfsk_dashboard.png)

## Repository Contents
* `scripts/inmarsat_final_protocol_dashboard.py` — 32-tone FFT demodulator, symbol-lag frame synchronizer, and 4-panel waterfall/autocorrelation/frame-matrix dashboard generator.
* `scripts/inmarsat_rs31_15_solver.py` — $\text{GF}(2^5)$ Reed-Solomon `RS(31,15)` polynomial, symbol-mapping, and stride verification suite.
* `results/inmarsat_d_demodulated_symbols.csv` — All 231 demodulated symbols (`0..31`), timestamps, frame/slot indices, frequency residuals (`Hz`), per-tone SNR (`dB`), and 5-bit binary payloads.
* `results/inmarsat_d_complete_forensics.json` — Complete RF, modulation, and aligned 20-byte frame matrix report.

---

## Author & License

- **Author:** Shahnawaz Khurram — Principal RF & DSP Engineer
- **Organization:** [Signal Research Lab](https://github.com/signalresearchlab-dotcom)
- **License:** MIT License (`Copyright (c) 2026 Shahnawaz Khurram — Signal Research Lab`)

## Consulting, Custom R&D & Collaboration

![Signal Research Lab — Consulting & Collaboration](https://raw.githubusercontent.com/signalresearchlab-dotcom/inmarsat-d-satellite-32mfsk-decoder/main/SIGNAL_RESEARCH_LAB_SERVICES.png)
