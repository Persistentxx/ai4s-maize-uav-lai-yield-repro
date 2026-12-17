#!/usr/bin/env python3
"""Digitize Figures 1 and 2 from the Wang et al. (2020) PDF.

The published paper does not provide the original UAV/LAI/yield tables.
This script therefore extracts transparent, pixel-based derivatives from the
published figures and records all calibration and quality-control settings.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from PIL import Image


SCATTER_SPECS = {
    "GNDVI": {
        "xref": 159,
        "x0": 60.5,
        "dx": 55.0,
        "y0": 21.5,
        "dy": -51.0,
    },
    "EVI": {
        "xref": 162,
        "x0": 67.5,
        "dx": 60.4,
        "y0": 24.5,
        "dy": -50.8,
    },
    "NDVI": {
        "xref": 160,
        "x0": 64.5,
        "dx": 57.6,
        "y0": 16.5,
        "dy": -51.4,
    },
}

HEATMAP_ROWS = [
    ("NDVI", 238, 243),
    ("EVI", 374, 381),
    ("SAVI", 510, 519),
    ("OSAVI", 646, 658),
    ("GNDVI", 782, 798),
]

HEATMAP_PERIODS = [
    ("T1", "拔节期 Jointing", 472, 2238),
    ("T2", "抽雄期 Tasseling", 637, 2408),
    ("T3", "吐丝期 Silking", 802, 2577),
    ("T1-3", "多生育期累积 Multiple growth", 968, 2746),
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def digitize_scatter(pdf: pymupdf.Document, work_dir: Path) -> tuple[list[dict], dict]:
    work_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    audit: dict = {
        "method": "hollow-square template matching",
        "template_outer_px": [12, 12],
        "template_inner_white_px": [8, 8],
        "dark_threshold_gray": 140,
        "score_formula": "0.70 * border_dark_fraction + 0.30 * inner_white_fraction",
        "border_dark_min": 0.68,
        "inner_white_min": 0.25,
        "candidate_score_threshold": 0.79,
        "non_max_suppression_radius_px": 5,
        "selected_per_panel": 30,
        "panels": {},
    }

    for index_name, spec in SCATTER_SPECS.items():
        pix = pymupdf.Pixmap(pdf, spec["xref"])
        png_path = work_dir / f"scatter_{index_name}.png"
        pix.save(png_path)
        gray = np.asarray(Image.open(png_path).convert("L"), dtype=float)

        dark = (gray < audit["dark_threshold_gray"]).astype(float)
        white = 1.0 - dark
        outer = np.zeros((12, 12), dtype=float)
        outer[:2, :] = 1.0
        outer[-2:, :] = 1.0
        outer[:, :2] = 1.0
        outer[:, -2:] = 1.0
        border_score = cv2.filter2D(dark, -1, outer, anchor=(0, 0))
        inner_score = cv2.filter2D(
            white, -1, np.ones((8, 8), dtype=float), anchor=(0, 0)
        )
        score = 0.70 * border_score / 80.0 + 0.30 * inner_score / 64.0
        valid = (border_score / 80.0 >= audit["border_dark_min"]) & (
            inner_score / 64.0 >= audit["inner_white_min"]
        )
        score = np.where(valid, score, 0.0)

        # Axis positions and plot interior are recovered from long axes/ticks.
        y_axis_x = round(spec["x0"])
        x_axis_y = round(spec["y0"] - spec["dy"] * 5)
        x_right = round(spec["x0"] + spec["dx"] * 5)
        y_top = round(spec["y0"])

        mask = (score >= audit["candidate_score_threshold"]).astype(np.uint8)
        count, labels, _, _ = cv2.connectedComponentsWithStats(mask, 8)
        candidates: list[tuple[float, float, float]] = []
        for component in range(1, count):
            ys, xs = np.where(labels == component)
            best = int(np.argmax(score[ys, xs]))
            top_left_x = int(xs[best])
            top_left_y = int(ys[best])
            if (
                y_axis_x + 8 <= top_left_x <= x_right - 10
                and y_top + 3 <= top_left_y <= x_axis_y - 10
            ):
                candidates.append(
                    (
                        float(score[top_left_y, top_left_x]),
                        top_left_x + 5.5,
                        top_left_y + 5.5,
                    )
                )

        candidates.sort(reverse=True)
        suppressed: list[tuple[float, float, float]] = []
        radius_sq = audit["non_max_suppression_radius_px"] ** 2
        for candidate in candidates:
            if all(
                (candidate[1] - kept[1]) ** 2 + (candidate[2] - kept[2]) ** 2
                >= radius_sq
                for kept in suppressed
            ):
                suppressed.append(candidate)

        selected = suppressed[: audit["selected_per_panel"]]
        if len(selected) != audit["selected_per_panel"]:
            raise RuntimeError(
                f"{index_name}: expected 30 scatter markers, found {len(selected)}"
            )

        for point_id, (template_score, center_x, center_y) in enumerate(
            sorted(selected, key=lambda item: item[1]), start=1
        ):
            measured = 3.0 + (center_x - spec["x0"]) / spec["dx"]
            predicted = 8.0 + (center_y - spec["y0"]) / spec["dy"]
            rows.append(
                {
                    "vegetation_index": index_name,
                    "point_id": point_id,
                    "measured_lai": round(measured, 3),
                    "predicted_lai": round(predicted, 3),
                    "template_score": round(template_score, 4),
                    "panel_x_px": round(center_x, 1),
                    "panel_y_px": round(center_y, 1),
                }
            )

        audit["panels"][index_name] = {
            "xref": spec["xref"],
            "panel_pixels": [int(gray.shape[1]), int(gray.shape[0])],
            "axis_calibration_px": {
                "x_value_3_pixel": spec["x0"],
                "x_px_per_unit": spec["dx"],
                "y_value_8_pixel": spec["y0"],
                "y_px_per_unit": spec["dy"],
            },
            "raw_candidate_count": len(candidates),
            "after_nms_count": len(suppressed),
            "selected_count": len(selected),
            "selected_score_min": round(min(item[0] for item in selected), 4),
            "selected_score_max": round(max(item[0] for item in selected), 4),
        }

    return rows, audit


def nearest_gradient_value(
    gray_value: int, gradient: np.ndarray, y_start: int, y_end: int, top: float, bottom: float
) -> tuple[float, int, float]:
    distances = np.abs(gradient.astype(float) - float(gray_value))
    nearest = int(np.argmin(distances))
    return (
        float(y_start + nearest),
        float(y_start + nearest),
        top + nearest * (bottom - top) / float(y_end - y_start),
    )


def digitize_heatmaps(pdf: pymupdf.Document, work_dir: Path) -> tuple[list[dict], dict]:
    work_dir.mkdir(parents=True, exist_ok=True)
    figure_path = work_dir / "figure2_final_render.png"
    page = pdf[3]
    clip = pymupdf.Rect(95, 330, 505, 455)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(8, 8), clip=clip, alpha=False)
    pix.save(figure_path)
    gray = np.asarray(Image.open(figure_path).convert("L"), dtype=np.uint8)

    calibrations = {
        "R2": {
            "gradient_x_px": 1100,
            "y_start_px": 171,
            "y_end_px": 854,
            "top_value": 1.0,
            "bottom_value": 0.2,
            "decimals": 3,
        },
        "RMSE": {
            "gradient_x_px": 2900,
            "y_start_px": 171,
            "y_end_px": 873,
            "top_value": 1000.0,
            "bottom_value": 200.0,
            "decimals": 1,
        },
    }
    rows: list[dict] = []
    for metric, calibration in calibrations.items():
        y_start = calibration["y_start_px"]
        y_end = calibration["y_end_px"]
        gradient = gray[y_start : y_end + 1, calibration["gradient_x_px"]]
        for index_name, left_y, right_y in HEATMAP_ROWS:
            y = left_y if metric == "R2" else right_y
            for period, period_label, left_x, right_x in HEATMAP_PERIODS:
                x = left_x if metric == "R2" else right_x
                shade = int(gray[y, x])
                gradient_y, _, value = nearest_gradient_value(
                    shade,
                    gradient,
                    y_start,
                    y_end,
                    calibration["top_value"],
                    calibration["bottom_value"],
                )
                rows.append(
                    {
                        "metric": metric,
                        "vegetation_index": index_name,
                        "period": period,
                        "period_label": period_label,
                        "value": round(value, calibration["decimals"]),
                        "gray_level": shade,
                        "gradient_position_px": round(gradient_y, 1),
                    }
                )

    audit = {
        "method": "cell center grayscale lookup in the adjacent colorbar gradient",
        "classification": "two 5x4 grayscale heatmaps, not bar charts",
        "rows": [row[0] for row in HEATMAP_ROWS],
        "columns": [column[0] for column in HEATMAP_PERIODS],
        "cell_count": len(rows),
        "calibrations": calibrations,
        "limitation": "The printed grayscale bins are coarse; values are digitized estimates, not original model outputs.",
    }
    return rows, audit


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True, type=Path)
    parser.add_argument("--out-dir", default=Path("data/digitized"), type=Path)
    parser.add_argument("--work-dir", default=Path("tmp/digitization"), type=Path)
    args = parser.parse_args()

    pdf_path = args.pdf.resolve()
    document = pymupdf.open(pdf_path)
    if len(document) != 6:
        raise RuntimeError(f"Expected the 6-page article, got {len(document)} pages")

    scatter_rows, scatter_audit = digitize_scatter(document, args.work_dir / "scatter")
    heatmap_rows, heatmap_audit = digitize_heatmaps(document, args.work_dir / "heatmap")
    write_csv(args.out_dir / "lai_scatter_digitized.csv", scatter_rows)
    write_csv(args.out_dir / "yield_heatmap_digitized.csv", heatmap_rows)

    audit = {
        "source_sha256": sha256_file(pdf_path),
        "page_count": len(document),
        "scatter": scatter_audit,
        "heatmap": heatmap_audit,
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "digitization_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(
        f"Digitized {len(scatter_rows)} scatter markers and {len(heatmap_rows)} heatmap cells."
    )


if __name__ == "__main__":
    main()
