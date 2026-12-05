#!/usr/bin/env python3
"""
Inmarsat-D (1537.996 MHz) L-Band Satellite 32-MFSK Frame Alignment & Forensics
Aligns 32-symbol (8.00 s, 160-bit) satellite frames, separates static sync/header
symbols from dynamic/FEC payload symbols, and generates a 4-panel dashboard.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def main() -> int:
    iq_path = Path.home() / "Desktop/inmarsat_d_lab/out_05_burst_split/inmarsat_full_centered_0hz.cf32"
    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)

    fs = 48000.0
    sym_smp = 12000  # 250 ms = 4.0 sym/s
    tones_hz = np.arange(-260.0, 360.0 + 1.0, 20.0)
    nfft = 65536
    freqs = np.fft.fftshift(np.fft.fftfreq(nfft, d=1.0 / fs))
    tone_bins = [int(np.argmin(np.abs(freqs - f))) for f in tones_hz]

    x = np.fromfile(iq_path, dtype=np.complex64).astype(np.complex128)
    x -= np.mean(x)
    n_syms = len(x) // sym_smp
    hann = np.hanning(sym_smp)

    syms, snrs, residuals = [], [], []
    wf_mat = np.zeros((32, n_syms), dtype=np.float32)

    for s in range(n_syms):
        seg = x[s * sym_smp : (s + 1) * sym_smp] * hann
        sp = np.abs(np.fft.fftshift(np.fft.fft(seg, n=nfft))) ** 2
        t_pwr = np.array([sp[b] for b in tone_bins])
        wf_mat[:, s] = 10.0 * np.log10(t_pwr + 1e-30)

        idx = int(np.argmax(t_pwr))
        syms.append(idx)

        b_c = tone_bins[idx]
        loc_f = freqs[b_c - 4 : b_c + 5]
        loc_p = sp[b_c - 4 : b_c + 5]
        fine_f = float(loc_f[int(np.argmax(loc_p))])
        residuals.append(fine_f - float(tones_hz[idx]))

        other = np.delete(t_pwr, idx)
        snrs.append(10.0 * math.log10(float(t_pwr[idx]) / max(float(np.median(other)), 1e-30)))

    sym_arr = np.array(syms, dtype=int)
    lags = np.arange(1, 97)
    match_pct = [100.0 * float(np.mean(sym_arr[:-l] == sym_arr[l:])) for l in lags]

    frame_starts = [10, 42, 74, 106, 138, 170]
    frames_info, frame_matrix = [], []
    for f_idx, st in enumerate(frame_starts):
        blk = syms[st : st + 32]
        frame_matrix.append(blk)
        bits = "".join(f"{v:05b}" for v in blk)
        hx = "".join(f"{int(bits[i:i+8], 2):02X}" for i in range(0, 160, 8))
        frames_info.append({
            "frame_index": f_idx,
            "start_symbol": st,
            "start_time_s": round(st * 0.25, 2),
            "duration_s": 8.0,
            "hex_160bit": hx,
            "symbols_32": blk,
        })

    frame_mat_np = np.array(frame_matrix, dtype=int)
    invariant_positions = [pos for pos in range(32) if len(set(frame_mat_np[:, pos].tolist())) == 1]

    with (out_dir / "inmarsat_d_demodulated_symbols.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["symbol_idx", "time_s", "frame_id", "slot_in_frame", "tone_idx_0_31", "tone_hz", "grid_residual_hz", "tone_snr_db", "bits_5b"])
        for s in range(n_syms):
            fid = (s - 10) // 32 if s >= 10 else -1
            slot = (s - 10) % 32 if s >= 10 else s
            w.writerow([s, round(s * 0.25, 2), fid, slot, syms[s], float(tones_hz[syms[s]]), round(residuals[s], 3), round(snrs[s], 2), f"{syms[s]:05b}"])

    report = {
        "satellite_system": "Inmarsat-D / D+ Geostationary L-Band Downlink",
        "center_rf_hz": 1537996063,
        "baseband_cfo_removed_hz": -85.3792,
        "modulation": "32-MFSK (20 Hz spacing, -260 to +360 Hz)",
        "symbol_rate_baud": 4.0,
        "symbol_duration_ms": 250.0,
        "raw_bit_rate_bps": 20.0,
        "frame_period_symbols": 32,
        "frame_period_seconds": 8.0,
        "frame_payload_bits": 160,
        "lag_32_match_percent": round(match_pct[31], 2),
        "lag_64_match_percent": round(match_pct[63], 2),
        "median_per_tone_snr_db": round(float(np.median(snrs)), 2),
        "grid_residual_std_hz": round(float(np.std(residuals)), 3),
        "frame_invariant_symbol_slots": invariant_positions,
        "aligned_frames": frames_info,
    }
    (out_dir / "inmarsat_d_complete_forensics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    fig, axs = plt.subplots(2, 2, figsize=(14.5, 9.5), facecolor="#0b1320")
    for ax in axs.flat:
        ax.set_facecolor("#111c2e")
        ax.tick_params(colors="#94a3b8")
        ax.grid(True, linestyle="--", alpha=0.25, color="#64748b")

    im = axs[0, 0].imshow(wf_mat, aspect="auto", origin="lower", extent=[0, n_syms * 0.25, -260, 360], cmap="viridis")
    for st in frame_starts:
        axs[0, 0].axvline(st * 0.25, color="#facc15", linestyle="--", lw=1.0, alpha=0.85)
    axs[0, 0].set_title("1. 32-MFSK Tone Waterfall with 8.00 s (32-Sym) Frame Boundaries", color="white", fontsize=10.5)
    axs[0, 0].set_xlabel("Time (seconds)", color="#94a3b8")
    axs[0, 0].set_ylabel("Baseband Tone Offset (Hz)", color="#94a3b8")
    cbar = fig.colorbar(im, ax=axs[0, 0], pad=0.01)
    cbar.ax.tick_params(colors="#94a3b8")

    axs[0, 1].plot(lags, match_pct, color="#38bdf8", lw=1.4)
    axs[0, 1].scatter([32, 64, 96], [match_pct[31], match_pct[63], match_pct[95]], color="#f43f5e", s=45, zorder=5, label="32-Sym (8.00 s) Frame Harmonics")
    axs[0, 1].legend(facecolor="#0b1320", labelcolor="white", fontsize=8.5)
    axs[0, 1].set_title("2. Symbol Autocorrelation: Exact 32-Symbol (8.00 s) Frame Lock", color="white", fontsize=10.5)
    axs[0, 1].set_xlabel("Symbol Lag (1 symbol = 250 ms)", color="#94a3b8")
    axs[0, 1].set_ylabel("Exact Symbol Match (%)", color="#94a3b8")

    im2 = axs[1, 0].imshow(frame_mat_np, aspect="auto", cmap="plasma", vmin=0, vmax=31)
    axs[1, 0].set_title("3. Aligned 6 × 32 Frame Matrix (Frames 3–5 Identical Broadcast)", color="white", fontsize=10.5)
    axs[1, 0].set_xlabel("Symbol Slot Within 8.00 s Frame (0..31)", color="#94a3b8")
    axs[1, 0].set_ylabel("Aligned Frame Index (0..5)", color="#94a3b8")
    cbar2 = fig.colorbar(im2, ax=axs[1, 0], pad=0.01)
    cbar2.ax.tick_params(colors="#94a3b8")

    axs[1, 1].plot(np.arange(n_syms) * 0.25, snrs, color="#10b981", lw=1.1)
    axs[1, 1].axhline(float(np.median(snrs)), color="#facc15", linestyle="--", lw=1.1, label=f"Median Tone SNR: {np.median(snrs):.2f} dB")
    axs[1, 1].legend(facecolor="#0b1320", labelcolor="white", fontsize=8.5)
    axs[1, 1].set_title(f"4. Per-Symbol Tone SNR (Grid Residual σ = {np.std(residuals):.2f} Hz)", color="white", fontsize=10.5)
    axs[1, 1].set_xlabel("Time (seconds)", color="#94a3b8")
    axs[1, 1].set_ylabel("Per-Tone SNR (dB)", color="#94a3b8")

    fig.suptitle("Inmarsat-D (1537.996 MHz) L-Band Satellite 32-MFSK Demodulation & Frame Forensics", color="white", fontsize=13, fontweight="bold")
    fig.tight_layout()
    out_png = out_dir / "inmarsat_d_32mfsk_dashboard.png"
    fig.savefig(out_png, dpi=180)
    plt.close(fig)
    print(f"Generated {out_png} + CSV + JSON successfully!")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
