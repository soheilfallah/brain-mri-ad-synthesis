"""
figstyle.py — one import that makes matplotlib figures journal-ready.

Drop this file next to your plotting script (or add its folder to sys.path) and:

    from figstyle import apply_style, WONG, save_publication, COLS
    apply_style()
    fig, ax = plt.subplots(figsize=(COLS['single'], 2.4))
    ax.plot(x, y, color=WONG['blue'])
    ...
    save_publication(fig, 'figures/fig4_fid_infinity')   # -> .pdf + .png @600dpi

Design goals (see references/ for the why):
  * colourblind-safe Wong/Okabe-Ito palette
  * 8–9 pt fonts, thin lines, small markers, top/right spines off
  * vector PDF + 600-dpi PNG, TrueType-embedded, true minus signs
  * never distort image panels (square stays square)

No values are ever hardcoded here — this module only styles. Your script must
READ every plotted number from a data file so the figure stays reproducible.
"""
from __future__ import annotations
import os
import matplotlib as mpl
import matplotlib.pyplot as plt

# --------------------------------------------------------------------------
# Colours — Wong (2011) Nat. Methods 8:441 / Okabe–Ito. Colourblind-safe.
# --------------------------------------------------------------------------
WONG = {
    "blue":    "#0072B2",   # primary series
    "vermillion": "#D55E00",  # secondary / contrast series
    "green":   "#009E73",   # third series
    "purple":  "#CC79A7",   # fourth series
    "orange":  "#E69F00",
    "skyblue": "#56B4E9",
    "yellow":  "#F0E442",
    "black":   "#000000",
}
# Neutral greys for baselines, reference lines, control distributions, CI bands.
GREY  = {"line": "#555555", "light": "#7f7f7f", "fill": "#cccccc", "axis": "#333333"}

# Ordered cycle actually used for multi-series plots.
CYCLE = [WONG["blue"], WONG["vermillion"], WONG["green"], WONG["purple"],
         WONG["orange"], WONG["skyblue"], WONG["yellow"], WONG["black"]]

# Sequential / diverging maps for images (never use 'jet'/'rainbow').
SEQ_CMAP  = "viridis"    # or "cividis" (also CVD-safe) for continuous data
GRAY_CMAP = "gray"       # MRI / greyscale anatomy
DIVERGING = "RdBu_r"     # signed error / difference maps, centre at 0

# --------------------------------------------------------------------------
# Standard column widths (inches). Convert cm with cm/2.54.
# --------------------------------------------------------------------------
COLS = {
    "single":  3.5,    # ~8.9 cm single-column (MDPI/Nature/IEEE)
    "onehalf": 5.0,    # ~12.7 cm
    "double":  7.16,   # ~18.2 cm full text width (MDPI ~17 cm; keep <=7.1 in Word)
    "mdpi_text_cm": 17.0,   # target Word placement width, aspect locked
}


def apply_style(style_path: str | None = None) -> None:
    """Apply the academic stylesheet. Looks for academic.mplstyle in ../assets/
    (skill layout) then the same folder (flat layout); falls back to inline
    rcParams if neither is found."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = []
    if style_path:
        candidates.append(style_path)
    candidates.append(os.path.normpath(os.path.join(here, "..", "assets", "academic.mplstyle")))
    candidates.append(os.path.join(here, "academic.mplstyle"))
    used = next((c for c in candidates if os.path.exists(c)), None)
    if used:
        plt.style.use(used)
    else:
        _inline_rcparams()
    # These two always matter and are cheap to re-assert.
    mpl.rcParams["pdf.fonttype"] = 42
    mpl.rcParams["ps.fonttype"] = 42
    mpl.rcParams["axes.unicode_minus"] = True


def _inline_rcparams() -> None:
    mpl.rcParams.update({
        "figure.dpi": 150, "savefig.dpi": 600, "figure.figsize": (3.5, 2.6),
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans", "Liberation Sans"],
        "font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8,
        "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
        "lines.linewidth": 1.0, "lines.markersize": 3.5, "axes.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#333333", "xtick.color": "#333333", "ytick.color": "#333333",
        "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 3, "ytick.major.size": 3,
        "legend.frameon": False, "axes.grid": False,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
        "savefig.facecolor": "white",
        "axes.prop_cycle": mpl.cycler(color=CYCLE),
        "pdf.fonttype": 42, "ps.fonttype": 42, "axes.unicode_minus": True,
    })
    mpl.rcParams["axes.prop_cycle"] = mpl.cycler(color=CYCLE)


def save_publication(fig, path_stem: str, dpi: int = 600,
                     formats=("pdf", "png"), close: bool = False) -> list[str]:
    """Save one figure as vector PDF + high-dpi raster with consistent settings.
    `path_stem` has no extension: 'figures/fig4_fid_infinity'."""
    os.makedirs(os.path.dirname(os.path.abspath(path_stem)) or ".", exist_ok=True)
    out = []
    for ext in formats:
        p = f"{path_stem}.{ext}"
        fig.savefig(p, dpi=dpi, bbox_inches="tight", pad_inches=0.02,
                    facecolor="white")
        if ext.lower() in ("png", "tif", "tiff"):
            _flatten_on_white(p, dpi)   # drop alpha -> flat RGB on white
        out.append(p)
    if close:
        plt.close(fig)
    return out


def _flatten_on_white(path: str, dpi: int) -> None:
    """MDPI wants flat RGB on white, not RGBA. Composite any alpha onto white and
    re-embed the dpi. Silently no-op if PIL is unavailable."""
    try:
        from PIL import Image
    except Exception:
        return
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    im.save(path, dpi=(dpi, dpi))


# --------------------------------------------------------------------------
# Small axis helpers
# --------------------------------------------------------------------------
def clean_axes(ax) -> None:
    """Belt-and-braces: hide top/right spines even if a style wasn't applied."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(top=False, right=False)


def panel_label(ax, text: str, x: float = -0.15, y: float = 1.05,
                weight: str = "bold", size: float = 9) -> None:
    """Add a subfigure label ('a', 'b', ...) in axes-fraction coordinates.
    Use lowercase letters, no parentheses baked in (MDPI uses (a), (b) in the
    caption; a bare bold letter on the panel is the safe, common choice)."""
    ax.text(x, y, text, transform=ax.transAxes, fontsize=size,
            fontweight=weight, va="bottom", ha="right")


def square_image_ax(ax, img, cmap=GRAY_CMAP, vmin=None, vmax=None):
    """Show an image with true 1:1 pixels — anatomy/structure is never stretched.
    Turns axis off (image panels carry no ticks)."""
    im = ax.imshow(img, cmap=cmap, vmin=vmin, vmax=vmax,
                   interpolation="nearest", aspect="equal")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    return im


def add_scale_bar(ax, length_px: float, label: str, loc=(0.06, 0.06),
                  color="white", lw=2.5, pad=0.02):
    """Draw a scale bar on an image panel (length in pixels). `label` e.g. '10 mm'.
    Scale bars are strongly preferred over stating resolution in the caption for
    microscopy; for registered MRI at known voxel size they're optional."""
    from matplotlib.transforms import blended_transform_factory
    x0, y0 = loc
    trans = ax.transAxes
    xdata0 = ax.get_xlim()[0]
    # convert pixel length to axes fraction
    xr = ax.get_xlim()[1] - ax.get_xlim()[0]
    frac = length_px / abs(xr)
    ax.plot([x0, x0 + frac], [y0, y0], transform=trans, color=color,
            lw=lw, solid_capstyle="butt")
    ax.text(x0 + frac / 2, y0 + pad, label, transform=trans, color=color,
            ha="center", va="bottom", fontsize=7)


if __name__ == "__main__":
    # Smoke test with DUMMY data (never ship a figure built from this block).
    import tempfile
    import numpy as np
    apply_style()
    fig, ax = plt.subplots(figsize=(COLS["single"], 2.3))
    x = np.linspace(0, 10, 50)
    ax.plot(x, np.sin(x), color=WONG["blue"], label="series A")
    ax.plot(x, np.cos(x), color=WONG["vermillion"], label="series B")
    ax.set_xlabel("x"); ax.set_ylabel("value"); ax.legend()
    clean_axes(ax)
    stem = os.path.join(tempfile.gettempdir(), "_figstyle_smoketest")
    print("saved:", save_publication(fig, stem))
