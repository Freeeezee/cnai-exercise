"""Zeichnet den Verlauf aus signal.py als Diagramm (Zusatz, Aufgabe 2).

    python messen/signal_plot.py messen/signal-messung.tsv ../exercises/img/ex-4-signal.png

Braucht matplotlib (pip install matplotlib==3.10.8), anders als signal.py.
Die Phasen (Start und Ende jeder Laststufe in Sekunden seit Start von signal.py)
stammen aus der Messreihe vom 13.12.2026 und lassen sich mit --phase überschreiben.
"""

import argparse
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLAU, ORANGE = "#257de0", "#f47230"
TEXT, TEXT2, GRID, FLAECHE = "#191919", "#666666", "#e6e6e6", "#f3f3f3"
PHASEN = [("1 parallel", 5.0, 28.0), ("4 parallel", 36.0, 77.1), ("8 parallel", 85.1, 161.1)]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("tsv")
    p.add_argument("png")
    p.add_argument("--phase", nargs=3, action="append", metavar=("NAME", "VON", "BIS"))
    args = p.parse_args()
    phasen = [(n, float(a), float(b)) for n, a, b in args.phase] if args.phase else PHASEN

    zeilen = list(csv.DictReader(open(args.tsv), delimiter="\t"))
    t = [float(z["zeit"]) for z in zeilen]
    proc = [int(z["processing"]) for z in zeilen]
    defer = [int(z["deferred"]) for z in zeilen]
    cpu = [float(z["cpu_kerne"]) for z in zeilen]

    plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT2,
                         "xtick.color": TEXT2, "ytick.color": TEXT2})
    fig, (oben, unten) = plt.subplots(2, 1, sharex=True, figsize=(10, 5.6),
                                      gridspec_kw={"height_ratios": [1, 1], "hspace": 0.12})

    for ax in (oben, unten):
        for name, a, b in phasen:
            ax.axvspan(a, b, color=FLAECHE, zorder=0, linewidth=0)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(TEXT2)
        ax.tick_params(length=0)

    for name, a, b in phasen:
        oben.text((a + b) / 2, 9.2, name, ha="center", va="bottom", color=TEXT2, fontsize=9)

    # Oben: Warteschlange. Zwei Linien, deferred zusätzlich gestrichelt.
    oben.step(t, proc, where="post", color=BLAU, linewidth=2, label="requests_processing (im Slot)")
    oben.step(t, defer, where="post", color=ORANGE, linewidth=2, linestyle=(0, (4, 2)),
              label="requests_deferred (wartet)")
    oben.set_ylim(-0.3, 10)
    oben.set_yticks([0, 2, 4, 6, 8])
    oben.set_ylabel("Anfragen")
    oben.axhline(4, color=TEXT2, linewidth=0.8, linestyle=":")
    oben.text(t[-1], 4.25, "--parallel 4 (Slots)", ha="right", va="bottom", color=TEXT2, fontsize=8)
    oben.legend(loc="upper left", frameon=False, fontsize=8, ncol=2, bbox_to_anchor=(0, 0.92))
    oben.set_title("llama-server unter Last: Warteschlange und CPU (Qwen2.5-3B Q4_K_M, Apple M2)",
                   loc="left", fontsize=11, color=TEXT, pad=22)

    # Unten: CPU, eigene Achse statt zweiter y-Skala.
    unten.plot(t, cpu, color=BLAU, linewidth=2)
    unten.axhline(4, color=TEXT2, linewidth=0.8, linestyle=":")
    unten.text(t[-1], 4.05, "CPU-Limit 4 Kerne", ha="right", va="bottom", color=TEXT2, fontsize=8)
    unten.set_ylim(0, 4.6)
    unten.set_yticks([0, 1, 2, 3, 4])
    unten.set_ylabel("CPU-Kerne belegt")
    unten.set_xlabel("Sekunden seit Start von signal.py")
    unten.set_xlim(0, t[-1] + 8)

    fig.savefig(args.png, dpi=160, bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()
