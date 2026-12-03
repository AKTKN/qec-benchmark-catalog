"""Render the repository's workflow illustration (optional matplotlib dependency)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


def main() -> None:
    matplotlib.rcParams.update({"svg.fonttype": "none", "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(12, 9.4))
    fig.patch.set_facecolor("white")
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    fig.subplots_adjust(left=0.025, right=0.975, bottom=0.025, top=0.98)

    ink = "#203249"
    edge = "#A7B8C9"
    arrow = "#5B7189"

    def box(x, y, w, h, title, subtitle, color="#F4F7FA"):
        ax.add_patch(FancyBboxPatch((x, y), w, h,
                     boxstyle="round,pad=0.012,rounding_size=0.012",
                     linewidth=1.25, edgecolor=edge, facecolor=color, zorder=3))
        ax.text(x + w / 2, y + h * 0.65, title, ha="center", va="center",
                fontsize=16, fontweight="bold", color=ink, zorder=4)
        ax.text(x + w / 2, y + h * 0.28, subtitle, ha="center", va="center",
                fontsize=11.5, color="#445A70", zorder=4)

    def arr(a, b, style="-|>"):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style,
                     mutation_scale=14, linewidth=1.5, color=arrow,
                     shrinkA=0, shrinkB=0, zorder=2))

    ax.text(0.5, 0.977, "Circuit retrieval and consumption", ha="center",
            va="top", fontsize=23, color=ink, fontweight="bold")
    ax.text(0.5, 0.932, "One access contract for source-specific generators and published files",
            ha="center", va="top", fontsize=12.5, color="#526A82")

    box(0.21, 0.79, 0.58, 0.09, "Recipe ID + parameters + snapshot",
        "Discover with search / describe; retrieve with load")
    box(0.25, 0.645, 0.50, 0.09, "Resolve request",
        "Validate parameter domains and fix the source identity")
    box(0.035, 0.465, 0.43, 0.105, "Generator provider",
        "Pinned implementation and explicit generation arguments", "#EEF5FC")
    box(0.535, 0.465, 0.43, 0.105, "Artifact provider",
        "Pinned file, source checksum and reusable local cache", "#F0F6EF")
    box(0.25, 0.31, 0.50, 0.09, "Validate circuit and metadata",
        "Stim parsing, structural checks and provenance capture")
    box(0.21, 0.165, 0.58, 0.09, "CircuitBundle",
        "stim.Circuit + scientific metadata + resolved provenance", "#EEF1FA")
    box(0.16, 0.012, 0.68, 0.085, "qec-decoder-sim or another consumer",
        "Construct views and DEMs; sample shots and run decoders", "#F6F6F6")

    arr((0.5, 0.778), (0.5, 0.747))
    ax.plot([0.5, 0.5, 0.25, 0.25], [0.633, 0.608, 0.608, 0.582],
            color=arrow, linewidth=1.5, zorder=2)
    ax.plot([0.5, 0.75, 0.75], [0.608, 0.608, 0.582],
            color=arrow, linewidth=1.5, zorder=2)
    arr((0.25, 0.59), (0.25, 0.582))
    arr((0.75, 0.59), (0.75, 0.582))
    ax.plot([0.25, 0.25, 0.5], [0.453, 0.429, 0.429],
            color=arrow, linewidth=1.5, zorder=2)
    ax.plot([0.75, 0.75, 0.5], [0.453, 0.429, 0.429],
            color=arrow, linewidth=1.5, zorder=2)
    arr((0.5, 0.429), (0.5, 0.412))
    arr((0.5, 0.298), (0.5, 0.267))
    arr((0.5, 0.153), (0.5, 0.109))
    ax.text(0.80, 0.136, "Preparation ends", fontsize=10, color="#62788B", ha="right")
    ax.text(0.035, 0.69, "CATALOG", fontsize=10, color="#62788B", rotation=90,
            ha="center", va="center")

    dest = Path(__file__).resolve().parent
    fig.savefig(dest / "catalog_workflow.svg", metadata={"Date": None})
    fig.savefig(dest / "catalog_workflow.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
