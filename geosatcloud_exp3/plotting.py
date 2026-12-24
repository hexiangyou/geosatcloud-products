"""Original manuscript plotting layouts, with configurable export resolution."""
import json
from pathlib import Path
from io import BytesIO
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.ticker import FormatStrFormatter, MaxNLocator, MultipleLocator

def export_figure(fig, stem, out, dpi, reference_png=None, **kwargs):
    identical=None
    if reference_png is not None:
        buffer=BytesIO()
        fig.savefig(buffer,format="png",dpi=240,**kwargs)
        with Image.open(buffer) as im:
            candidate=np.asarray(im.convert("RGBA"))
        with Image.open(reference_png) as im:
            reference=np.asarray(im.convert("RGBA"))
        identical=bool(candidate.shape==reference.shape and np.array_equal(candidate,reference))
    png=out/(stem+".png")
    fig.savefig(png,dpi=dpi,**kwargs)
    with Image.open(png) as im:
        size=im.size
        im.convert("RGB").save(out/(stem+".tif"),compression="tiff_lzw",dpi=(dpi,dpi))
    fig.savefig(out/(stem+".pdf"),dpi=dpi,**kwargs)
    plt.close(fig)
    return dict(png=png.name,tiff=stem+".tif",pdf=stem+".pdf",
                pixels=size,export_dpi=dpi,original_240dpi_pixel_identical=identical)

def plot_water(geology, sentinel, common, stats, out, dpi, reference_png=None):
    chinese=False
    plt.rcParams["font.family"]="DejaVu Sans"
    plt.rcParams["axes.unicode_minus"]=False
    if geology.shape != sentinel.shape or geology.shape != common.shape:
        raise ValueError("Comparison rasters have different dimensions")
    if int(np.count_nonzero(common)) != stats["common_valid_pixels"]:
        raise ValueError("Common mask does not match archived metrics")

    x0, dx, _, y0, _, dy = stats["grid_geotransform"]
    height, width = geology.shape
    extent = [x0, x0 + width*dx, y0 + height*dy, y0]
    rows, cols = np.where(common)
    view = [x0 + max(0, cols.min()-30)*dx,
            x0 + min(width, cols.max()+31)*dx,
            y0 + min(height, rows.max()+31)*dy,
            y0 + max(0, rows.min()-30)*dy]

    fig, axes = plt.subplots(2, 2, figsize=(11.8, 9.4), dpi=200)
    fig.subplots_adjust(left=0.105, right=0.94, top=0.95, bottom=0.11,
                        wspace=0.23, hspace=0.24)
    index_cmap = plt.get_cmap("BrBG").copy()
    index_cmap.set_bad("#eeeeee")
    water_cmap = ListedColormap(["#e4dccb", "#1264a3"])
    water_cmap.set_bad("#eeeeee")
    for row, (sensor, date, values) in enumerate([
        ("Geology-1", stats["dz_date"], geology),
        ("Sentinel-2", stats["sentinel_date"], sentinel),
    ]):
        index = np.ma.masked_where(~common, values)
        binary = np.ma.masked_where(~common, (values > 0).astype(np.uint8))
        ax_index, ax_water = axes[row]
        image = ax_index.imshow(index, extent=extent, origin="upper",
                                cmap=index_cmap, vmin=-0.6, vmax=0.6,
                                interpolation="nearest")
        ax_water.imshow(binary, extent=extent, origin="upper",
                        cmap=water_cmap, vmin=0, vmax=1,
                        interpolation="nearest")
        cbar = fig.colorbar(image, ax=ax_index, fraction=0.045, pad=0.025, shrink=0.95)
        cbar.set_label("NDWI", rotation=90, labelpad=5)
        if chinese:
            ax_index.set_title(f"{sensor} {date}：NDWI 指数", fontsize=11)
            ax_water.set_title(f"{sensor} {date}：水体区域（NDWI > 0）", fontsize=11)
        else:
            ax_index.set_title(f"{sensor} {date}: NDWI", fontsize=11)
            ax_water.set_title(f"{sensor} {date}: Water (NDWI > 0)", fontsize=11)
        for ax in (ax_index, ax_water):
            ax.set_xlim(view[0], view[1])
            ax.set_ylim(view[2], view[3])
            ax.set_aspect("equal")
            ax.xaxis.set_major_locator(MaxNLocator(nbins=3))
            ax.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
            ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
            ax.grid(color="white", alpha=0.24, linewidth=0.5)
            ax.set_xlabel("经度 (°E)" if chinese else "Longitude (°E)", labelpad=5)
            ax.set_ylabel("纬度 (°N)" if chinese else "Latitude (°N)", labelpad=8)

    legend = [Patch(facecolor="#e4dccb", label="非水体" if chinese else "Non-water"),
              Patch(facecolor="#1264a3", label="水体" if chinese else "Water"),
              Patch(facecolor="#eeeeee", label="无效/云" if chinese else "Invalid/cloud")]
    fig.canvas.draw()
    right_edge = axes[1, 1].get_position().x1
    fig.legend(handles=legend, loc="lower right", bbox_to_anchor=(right_edge, 0.015),
               bbox_transform=fig.transFigure, ncol=3, frameon=False,
               borderaxespad=0, fontsize=9)
    return export_figure(fig,"Figure11_NDWI",out,dpi,reference_png,
                         facecolor="white",bbox_inches="tight",pad_inches=0.36)

def plot_vegetation(dz, s2, valid, extent, metrics, out, dpi, reference_png=None):
    chinese=False
    THRESHOLD=0.2
    plt.rcParams["font.family"]="DejaVu Sans"
    plt.rcParams["axes.unicode_minus"]=False
    fig, axes = plt.subplots(2, 2, figsize=(11.8, 9.4), dpi=200)
    fig.subplots_adjust(left=0.105, right=0.94, top=0.95, bottom=0.11,
                        wspace=0.23, hspace=0.24)

    cmap_ndvi = plt.get_cmap("RdYlGn").copy()
    cmap_ndvi.set_bad("#eeeeee")
    cmap_binary = ListedColormap(["#e9dfca", "#397b42"])
    cmap_binary.set_bad("#eeeeee")
    rows = [("Geology-1", dz), ("Sentinel-2", s2)]
    for row, (sensor, arr) in enumerate(rows):
        continuous = np.ma.masked_where(~valid, arr)
        classified = np.ma.masked_where(~valid, (arr >= THRESHOLD).astype(np.uint8))
        ax_index, ax_class = axes[row]
        img = ax_index.imshow(continuous, extent=extent, origin="upper",
                              cmap=cmap_ndvi, vmin=-0.2, vmax=0.8,
                              interpolation="nearest")
        ax_class.imshow(classified, extent=extent, origin="upper",
                        cmap=cmap_binary, vmin=0, vmax=1, interpolation="nearest")
        if chinese:
            ax_index.set_title(f"{sensor} 2026-05-10：NDVI 指数", fontsize=11)
            ax_class.set_title(f"{sensor} 2026-05-10：植被区域（NDVI ≥ {THRESHOLD:g}）", fontsize=11)
        else:
            ax_index.set_title(f"{sensor} {metrics['dz_date'] if sensor == 'Geology-1' else metrics['sentinel_date']}: NDVI", fontsize=11)
            ax_class.set_title(f"{sensor} {metrics['dz_date'] if sensor == 'Geology-1' else metrics['sentinel_date']}: Vegetation (NDVI ≥ {THRESHOLD:g})", fontsize=11)
        cbar = fig.colorbar(img, ax=ax_index, fraction=0.045, pad=0.025, shrink=0.95)
        cbar.set_label("NDVI", rotation=90, labelpad=5)
        for ax in (ax_index, ax_class):
            ax.set_xlim(extent[0], extent[1])
            ax.set_ylim(extent[2], extent[3])
            ax.xaxis.set_major_locator(MultipleLocator(0.05))
            ax.yaxis.set_major_locator(MultipleLocator(0.05))
            ax.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
            ax.yaxis.set_major_formatter(FormatStrFormatter("%.2f"))
            ax.grid(color="white", alpha=0.26, linewidth=0.5)
            ax.set_xlabel("经度 (°E)" if chinese else "Longitude (°E)", labelpad=5)
            ax.set_ylabel("纬度 (°N)" if chinese else "Latitude (°N)", labelpad=8)

    legend = [Patch(facecolor="#e9dfca", label="非植被" if chinese else "Non-vegetation"),
              Patch(facecolor="#397b42", label="植被" if chinese else "Vegetation"),
              Patch(facecolor="#eeeeee", label="无效/云" if chinese else "Invalid/cloud")]
    fig.canvas.draw()
    right_edge = axes[1, 1].get_position().x1
    fig.legend(handles=legend, loc="lower right", bbox_to_anchor=(right_edge, 0.015),
               bbox_transform=fig.transFigure, ncol=3, frameon=False,
               borderaxespad=0, fontsize=9)
    return export_figure(fig,"Figure12_NDVI",out,dpi,reference_png,
                         bbox_inches="tight",pad_inches=0.36)
