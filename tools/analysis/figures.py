#!/usr/bin/env python3
"""Draw the figures of the report from the product tables. Needs matplotlib:

    uv run --with matplotlib python tools/analysis/figures.py

Writes products/P-001/gain-vs-busy.svg, products/P-003/factor.svg, products/P-004/latency-throughput.svg and
products/P-007/threads.svg.
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("svg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
matplotlib.rcParams.update({"svg.hashsalt": "gpu-colocation", "font.size": 9, "axes.spines.top": False,
                            "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6,
                            "axes.axisbelow": True, "legend.frameon": False})
MODEL = {"text": ("Text", "#2a78d6"), "image": ("Image", "#008300"), "asr": ("Speech", "#e87ba4")}
CARD = {"l40s": ("L40S", "o", "-"), "h200": ("H200", "s", "--")}
ONE, MANY, INK = "#2a78d6", "#eb6834", "#555555"


def table(product):
    with (ROOT / "products" / product / "data.csv").open() as f:
        return list(csv.DictReader(f))


def save(fig, product, name):
    fig.savefig(ROOT / "products" / product / f"{name}.svg", metadata={"Date": None}, bbox_inches="tight")
    plt.close(fig)


def gain_vs_busy():
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    ax.axvspan(0.45, 0.6, ymin=1.2 / 1.45, color="#2a78d6", alpha=0.08, lw=0)
    ax.axvspan(0.9, 1.0, ymax=1.05 / 1.45, color="#2a78d6", alpha=0.08, lw=0)
    for x in (0.6, 0.9):
        ax.axvline(x, color=INK, lw=0.8, ls=":")
    ax.plot([0.45, 0.6], [1.2, 1.2], color=INK, lw=1.2)
    ax.plot([0.9, 1.0], [1.05, 1.05], color=INK, lw=1.2)
    ax.axhline(1, color="#999999", lw=0.8, ls="--")
    for x, y, text in ((0.525, 1.33, "idle: predicted\nG at least 1.2"), (0.95, 1.33, "busy: predicted\nG at most 1.05"),
                       (0.75, 1.33, "nothing predicted")):
        ax.text(x, y, text, ha="center", va="center", color=INK, fontsize=8)
    offset = {("asr", "h200"): (-10, 11), ("asr", "l40s"): (14, 11), ("image", "l40s"): (8, 10), ("text", "h200"): (34, 6),
              ("image", "h200"): (32, 3), ("text", "l40s"): (-34, -10)}
    for r in table("P-001"):
        (label, color), (card, marker, _) = MODEL[r["model"]], CARD[r["gpu"]]
        s, g = float(r["s"]), float(r["g"])
        if r["multi"] == "none":
            ax.plot(s, 0, marker, ms=8, mfc="white", mec=color, mew=1.8, clip_on=False, zorder=3)
        else:
            ax.errorbar(s, g, yerr=[[g - float(r["g_low"])], [float(r["g_high"]) - g]], fmt=marker, ms=7, color=color,
                        capsize=3, zorder=3)
        ax.annotate(f"{label} {card}", (s, g), xytext=offset[r["model"], r["gpu"]], textcoords="offset points",
                    ha="center", fontsize=8)
    ax.text(0.75, 0.24, "hollow: no tested setting with several\nprocesses was within the limit (G set to 0)",
            ha="center", color=INK, fontsize=8)
    ax.set(xlim=(0.45, 1.0), ylim=(0, 1.45), xlabel="GPU busy share s of the best single instance",
           ylabel="Replica gain G")
    save(fig, "P-001", "gain-vs-busy")


def latency_throughput():
    rows = table("P-004")
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.6), sharex=True)
    for row, card in zip(axes, CARD):
        for ax, model in zip(row, MODEL):
            here = [r for r in rows if r["gpu"] == card and r["model"] == model]
            for kind, color, marker, label in (("one process", ONE, "o", "one process (batch size beside point)"),
                                               ("several processes", MANY, "^", "several processes")):
                pts = [r for r in here if r["kind"] == kind]
                ax.plot([float(r["p95_over_limit"]) for r in pts], [float(r["items_per_s"]) for r in pts], marker,
                        color=color, ms=5, label=label)
                if kind == "one process":
                    for r in pts:
                        if r["setting"] in ("1x1", "1x32"):
                            ax.annotate(r["setting"][2:], (float(r["p95_over_limit"]), float(r["items_per_s"])),
                                        xytext=(-5, 1), textcoords="offset points", ha="right", fontsize=7, color=ONE)
            ax.axvline(1, color=INK, lw=1, ls=":")
            ax.set_xscale("log")
            ax.set_xticks([0.5, 1, 2, 5, 10, 20], ["0.5", "1", "2", "5", "10", "20"])
            ax.minorticks_off()
            ax.set_xlim(0.4, 24)
            ax.set_ylim(bottom=0)
            ax.margins(y=0.24)
            ax.set_title(f"{MODEL[model][0]}, {CARD[card][0]}", fontsize=9, pad=9)
    fig.supxlabel("p95 latency over the limit (log scale); right of the dotted line is over the limit", fontsize=9)
    fig.supylabel("Samples per second", fontsize=9)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout()
    save(fig, "P-004", "latency-throughput")


def threads():
    """Speech recognition on L40S, A5000 and A6000: every setting as run, and with the CPU threads of each process limited."""
    fig, axes = plt.subplots(3, 1, figsize=(6.4, 9), sharex=True)
    offsets = {"l40s": {"2x1": (-12, 2), "2x2": (-12, 3), "2x4": (-12, 3), "4x1": (13, -2), "8x1": (13, -4)},
               "a5000": {"2x1": (-13, -1), "2x2": (-20, 5), "2x4": (-13, 2), "4x2": (-13, 3), "8x1": (13, -6)},
               "a6000": {"2x1": (-13, 2), "2x2": (-13, 2), "2x4": (-13, 3), "4x1": (-12, 4), "4x2": (13, -4), "8x1": (13, -6)}}
    for ax, (card, title) in zip(axes, (("l40s", "L40S"), ("a5000", "RTX A5000"), ("a6000", "RTX A6000"))):
        ax.axvline(1, color=INK, lw=1, ls=":")
        seen = set()
        for r in (r for r in table("P-007") if r["gpu"] == card):
            one = r["setting"].startswith("1x")
            color, marker, who = (ONE, "o", "one process") if one else (MANY, "^", "several processes")
            x = [float(r["p95_over_limit_default"]), float(r["p95_over_limit_limited"])]
            y = [float(r["items_per_s_default"]), float(r["items_per_s_limited"])]
            ax.plot(x, y, color="#bbbbbb", lw=1, zorder=1)
            ax.plot(x[0], y[0], marker, ms=6, mfc="white", mec=color, mew=1.4, zorder=2,
                    label=None if who in seen else f"{who}, as run")
            ax.plot(x[1], y[1], marker, ms=6, color=color, zorder=3,
                    label=None if who in seen else f"{who}, threads limited")
            seen.add(who)
            label = r["setting"]
            if card == "a5000":  # 2x2 and 4x1 sit on one another there
                label = {"2x2": "2x2, 4x1", "4x1": None}.get(label, label)
            if not one and label:
                ax.annotate(label, (x[1], y[1]), xytext=offsets[card].get(r["setting"], (13, -3)),
                            textcoords="offset points", ha="center", fontsize=7)
            elif one and label in ("1x2", "1x4", "1x8"):
                ax.annotate(label, (x[1], y[1]), xytext=(14, -2) if (card, label) == ("a5000", "1x8") else (12, -9),
                            textcoords="offset points", ha="center", fontsize=7, color=ONE)
        ax.set_xscale("log")
        ax.set_xticks([0.7, 1, 1.5, 2, 3], ["0.7", "1", "1.5", "2", "3"])
        ax.minorticks_off()
        ax.set_ylim(bottom=0)
        ax.set_title(title, fontsize=9)
        ax.set_ylabel("Samples per second")
    axes[-1].set_xlabel("p95 latency over the limit (log scale); right of the dotted line is over the limit")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0), fontsize=8)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    save(fig, "P-007", "threads")


def factor():
    rows = table("P-003")
    fig, (left, right) = plt.subplots(1, 2, figsize=(7.2, 3.1))
    for model, (label, color) in MODEL.items():
        for card, (name, marker, line) in CARD.items():
            pts = [r for r in rows if r["model"] == model and r["gpu"] == card]
            x = [float(r["factor"]) for r in pts]
            left.plot(x, [float(r["s"]) for r in pts], line, marker=marker, ms=4, color=color, label=f"{label} {name}")
            right.plot(x, [float(r["g"]) for r in pts], line, color=color, lw=1.2)
            for r in pts:
                right.plot(float(r["factor"]), float(r["g"]), marker, ms=4, color=color,
                           mfc="white" if r["multi"] == "none" else color, clip_on=False)
    for y in (0.6, 0.9):
        left.axhline(y, color=INK, lw=0.8, ls=":")
    right.axhline(1, color=INK, lw=0.8, ls=":")
    left.set(ylabel="Busy share s", title="Idle at or below 0.6, busy at or above 0.9")
    right.set(ylabel="Replica gain G", ylim=(0, 1.1), title="Hollow: no setting within (G set to 0)")
    for ax in (left, right):
        ax.set_xticks([1.5, 1.75, 2, 2.5, 3], ["1.5\n(rule)", "1.75", "2", "2.5", "3"])
        ax.set_xlabel("Latency limit factor")
        ax.title.set_fontsize(9)
    handles, labels = left.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.12))
    fig.tight_layout()
    save(fig, "P-003", "factor")


if __name__ == "__main__":
    gain_vs_busy()
    factor()
    latency_throughput()
    threads()
