"""Shared chart style so all six projects look like one body of work."""
import matplotlib

matplotlib.use("Agg")  # save files without opening windows
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

NAVY = "#1F3A5F"
TEAL = "#2A9D8F"
GOLD = "#E9C46A"
CORAL = "#E76F51"
GREY = "#8D99AE"
PALETTE = [NAVY, TEAL, GOLD, CORAL, GREY, "#6D597A", "#264653", "#F4A261"]

plt.rcParams.update({
    "figure.figsize": (10, 6),
    "figure.dpi": 120,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.titleweight": "bold",
    "axes.titlesize": 14,
    "axes.prop_cycle": matplotlib.cycler(color=PALETTE),
    "font.size": 11,
})

dollars = FuncFormatter(lambda x, _: "$0" if x == 0 else (f"${x/1e6:.1f}M" if abs(x) >= 1e6 else f"${x/1e3:,.0f}K"))
percent = FuncFormatter(lambda x, _: f"{round(x * 100, 1):g}%")


def save(fig, path):
    from common.data import stamp_if_sample
    stamp_if_sample(fig)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  saved chart -> {path}")
