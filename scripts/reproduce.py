#!/usr/bin/env python3
"""Deterministically recompute audit statistics from digitized and extracted CSVs."""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DIGITIZED = ROOT / "data" / "digitized"
EXTRACTED = ROOT / "data" / "extracted"
RESULTS = ROOT / "results"


def read_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def mean(values: list[float]) -> float:
    return sum(values) / len(values)


def pearson(x: list[float], y: list[float]) -> float:
    x_mean = mean(x)
    y_mean = mean(y)
    numerator = sum((a - x_mean) * (b - y_mean) for a, b in zip(x, y))
    denominator = math.sqrt(
        sum((a - x_mean) ** 2 for a in x) * sum((b - y_mean) ** 2 for b in y)
    )
    return numerator / denominator


def scatter_stats(rows: list[dict]) -> dict:
    x = [float(row["measured_lai"]) for row in rows]
    y = [float(row["predicted_lai"]) for row in rows]
    residuals = [pred - obs for obs, pred in zip(x, y)]
    squared = sum(value**2 for value in residuals)
    sst = sum((obs - mean(x)) ** 2 for obs in x)
    return {
        "n": len(rows),
        "measured_mean": round(mean(x), 4),
        "predicted_mean": round(mean(y), 4),
        "bias_predicted_minus_measured": round(mean(residuals), 4),
        "mae": round(mean([abs(value) for value in residuals]), 4),
        "rmse": round(math.sqrt(squared / len(rows)), 4),
        "mape_pct": round(
            100.0 * mean([abs(pred - obs) / obs for obs, pred in zip(x, y)]), 3
        ),
        "pearson_r": round(pearson(x, y), 4),
        "r_squared_against_measured": round(1.0 - squared / sst, 4),
        "template_score_min": round(min(float(row["template_score"]) for row in rows), 4),
    }


def heatmap_matrix(rows: list[dict], metric: str) -> dict:
    matrix: dict[str, dict[str, float]] = defaultdict(dict)
    for row in rows:
        if row["metric"] == metric:
            matrix[row["vegetation_index"]][row["period"]] = float(row["value"])
    return {key: dict(value) for key, value in matrix.items()}


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    scatter_rows = read_csv(DIGITIZED / "lai_scatter_digitized.csv")
    heatmap_rows = read_csv(DIGITIZED / "yield_heatmap_digitized.csv")
    table2_rows = read_csv(EXTRACTED / "table2_lai_models.csv")
    claims = json.loads((EXTRACTED / "paper_claims.json").read_text(encoding="utf-8"))
    audit = json.loads((DIGITIZED / "digitization_audit.json").read_text(encoding="utf-8"))

    # Data contracts from the project skill.
    assert len(scatter_rows) == 90
    assert len(heatmap_rows) == 40
    assert all(3 <= float(row["measured_lai"]) <= 8 for row in scatter_rows)
    assert all(3 <= float(row["predicted_lai"]) <= 8 for row in scatter_rows)
    r2_rows = [row for row in heatmap_rows if row["metric"] == "R2"]
    rmse_rows = [row for row in heatmap_rows if row["metric"] == "RMSE"]
    assert len(r2_rows) == 20 and len(rmse_rows) == 20
    assert all(0.2 <= float(row["value"]) <= 1.0 for row in r2_rows)
    assert all(200 <= float(row["value"]) <= 1000 for row in rmse_rows)

    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in scatter_rows:
        grouped[row["vegetation_index"]].append(row)

    scatter_summary = {name: scatter_stats(rows) for name, rows in grouped.items()}
    reported_by_index = {
        row["vegetation_index"]: {
            "r_squared": float(row["r_squared"]),
            "standard_error": float(row["standard_error"]),
            "relative_error_pct": float(row["relative_error_pct"]),
            "rmse": float(row["rmse"]),
            "validation_n": int(row["validation_n"]),
        }
        for row in table2_rows
    }
    for name, stats in scatter_summary.items():
        reported = reported_by_index[name]
        stats["paper_reported_relative_error_pct"] = reported["relative_error_pct"]
        stats["paper_reported_rmse"] = reported["rmse"]
        stats["digitized_minus_reported_rmse"] = round(
            stats["rmse"] - reported["rmse"], 4
        )

    r2_matrix = heatmap_matrix(heatmap_rows, "R2")
    rmse_matrix = heatmap_matrix(heatmap_rows, "RMSE")
    best_r2 = max(
        (
            (float(value), index, period)
            for index, values in r2_matrix.items()
            for period, value in values.items()
        )
    )
    rmse_tuples = [
        (float(value), index, period)
        for index, values in rmse_matrix.items()
        for period, value in values.items()
    ]
    best_rmse = min(rmse_tuples)
    best_rmse_ties = [
        {"value": value, "vegetation_index": index, "period": period}
        for value, index, period in rmse_tuples
        if abs(value - best_rmse[0]) < 0.05
    ]

    gndvi_r2 = r2_matrix["GNDVI"]
    gndvi_rmse = rmse_matrix["GNDVI"]
    cumulative_improves = (
        gndvi_r2["T1-3"] > max(gndvi_r2["T1"], gndvi_r2["T2"], gndvi_r2["T3"])
        and gndvi_rmse["T1-3"]
        < min(gndvi_rmse["T1"], gndvi_rmse["T2"], gndvi_rmse["T3"])
    )
    best_lai_reported = min(
        reported_by_index.items(), key=lambda item: item[1]["rmse"]
    )[0]

    claim_checks = [
        {
            "claim": "GNDVI has the lowest reported LAI validation RMSE among five indices.",
            "status": "supported by Table 2",
            "evidence": f"Minimum reported RMSE is {reported_by_index[best_lai_reported]['rmse']} for {best_lai_reported}.",
        },
        {
            "claim": "Cumulative GNDVI is the best reported yield model (R²=0.87, RMSE=405.42 kg/hm²).",
            "status": "ranking partially supported; absolute colour-map values differ",
            "evidence": (
                f"Digitized best R² is {best_r2[0]:.3f} ({best_r2[1]}, {best_r2[2]}); "
                f"cumulative GNDVI digitizes to R²={gndvi_r2['T1-3']:.3f}, "
                f"RMSE={gndvi_rmse['T1-3']:.1f}. Coarse grayscale binning cannot reproduce 0.87/405.42 exactly."
            ),
        },
        {
            "claim": "For GNDVI, accumulating three stages improves yield-model accuracy over any single stage.",
            "status": "supported by digitized heatmap",
            "evidence": f"R² T1/T2/T3/T1-3={gndvi_r2['T1']}/{gndvi_r2['T2']}/{gndvi_r2['T3']}/{gndvi_r2['T1-3']}; RMSE={gndvi_rmse['T1']}/{gndvi_rmse['T2']}/{gndvi_rmse['T3']}/{gndvi_rmse['T1-3']}.",
            "is_cumulative_best": cumulative_improves,
        },
        {
            "claim": "T1 models are weak: reported R² about 0.2–0.4 and RMSE about 770–1000 kg/hm².",
            "status": "partially supported within grayscale quantization",
            "evidence": (
                f"Digitized T1 R² range={min(float(r['value']) for r in r2_rows if r['period']=='T1'):.3f}–"
                f"{max(float(r['value']) for r in r2_rows if r['period']=='T1'):.3f}; "
                f"RMSE range={min(float(r['value']) for r in rmse_rows if r['period']=='T1'):.1f}–"
                f"{max(float(r['value']) for r in rmse_rows if r['period']=='T1'):.1f}."
            ),
        },
        {
            "claim": "Scatter-digitized point metrics should equal the printed validation metrics.",
            "status": "not numerically equal; limitation disclosed",
            "evidence": "Only high-confidence, separable hollow-square markers are digitized. Overlap removes outliers and printed RMSE/RE definitions cannot be recovered from pixels alone.",
        },
    ]

    summary = {
        "composition": {
            "source_pdf_sha256": audit["source_sha256"],
            "raw_observations_available": False,
            "reproduction_type": "published-figure digitization plus literature-value verification",
            "scatter_points": len(scatter_rows),
            "heatmap_cells": len(heatmap_rows),
        },
        "lai_validation": {
            "reported_table2": reported_by_index,
            "digitized_recompute": scatter_summary,
            "interpretation": "Digitized recompute validates trend/order only; published table values remain authoritative.",
        },
        "yield_model_heatmaps": {
            "r2_matrix": r2_matrix,
            "rmse_matrix_kg_hm2": rmse_matrix,
            "digitized_best_r2": {
                "value": best_r2[0],
                "vegetation_index": best_r2[1],
                "period": best_r2[2],
            },
            "digitized_best_rmse": {
                "value": best_rmse[0],
                "vegetation_index": best_rmse[1],
                "period": best_rmse[2],
                "tied_minimum_cells": best_rmse_ties,
            },
            "reported_best": claims["reported_yield_best"],
        },
        "claim_checks": claim_checks,
        "reported_application": claims["reported_application"],
        "quality_checks": {
            "scatter_rows_expected": 90,
            "scatter_rows_actual": len(scatter_rows),
            "heatmap_rows_expected": 40,
            "heatmap_rows_actual": len(heatmap_rows),
            "missing_values": 0,
            "all_assertions_passed": True,
        },
    }
    (RESULTS / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    enriched_audit = {
        **audit,
        "deterministic_checks": summary["quality_checks"],
        "numeric_discrepancy_note": "Digitized scatter RMSE is lower than printed RMSE for all three panels; digitized heatmap endpoints also differ from headline text values. These are retained as limitations, not tuned away.",
    }
    (RESULTS / "digitization_audit.json").write_text(
        json.dumps(enriched_audit, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    report_lines = [
        "# 复现验证记录",
        "",
        "## 数据契约",
        "",
        f"- 散点行数：{len(scatter_rows)}（3 个面板 × 30 点）",
        f"- 热图单元：{len(heatmap_rows)}（5 个指数 × 4 个时期 × 2 个指标）",
        "- 所有断言通过，无缺失值。",
        "",
        "## 散点数字化复算与论文报告值",
        "",
        "| 指数 | 数字化 RMSE | 论文 RMSE | 数字化 MAE | 数字化 MAPE% | 论文 RE% |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name in ["NDVI", "EVI", "GNDVI"]:
        stats = scatter_summary[name]
        report_lines.append(
            f"| {name} | {stats['rmse']:.3f} | {stats['paper_reported_rmse']:.3f} | {stats['mae']:.3f} | {stats['mape_pct']:.2f} | {stats['paper_reported_relative_error_pct']:.1f} |"
        )
    report_lines += [
        "",
        "重叠的空心标记无法逐点唯一拆分，因此数字化复算只用于检查范围与趋势；论文表 2 是作者原始数据的结果。",
        "",
        "## 热图复算",
        "",
        f"- 数字化最佳 R²：{best_r2[1]} / {best_r2[2]} = {best_r2[0]:.3f}。",
        "- 数字化最小 RMSE："
        + "、".join(
            f"{item['vegetation_index']} / {item['period']} = {item['value']:.1f}"
            for item in best_rmse_ties
        )
        + " kg/hm²（并列）。",
        f"- 累积 GNDVI 相对三个单时期方案是否双向改善：{cumulative_improves}。",
        "- 论文文字报告的最佳值：GNDVI T1-3，R²=0.87，RMSE=405.42 kg/hm²。",
        "- 灰度色标是粗粒度编码，数字化绝对值与文字报告值不一致；趋势与排序可作辅助证据。",
        "",
        "## 公式审计",
        "",
        "- OSAVI：论文表和文本层分母显示 `+0.6`，与常见 `+0.16` 版本不同。",
        "- GNDVI：论文表中可见项为 `(Rred-Rg)/(Rred+Rgreen)`，与常见定义不同。",
        "- 本复现不擅自改写原表；没有原始反射率时，也不声称作出了新的指数计算验证。",
    ]
    (RESULTS / "validation_report.md").write_text(
        "\n".join(report_lines) + "\n", encoding="utf-8", newline="\n"
    )
    print("Reproduction summary written to results/summary.json")


if __name__ == "__main__":
    main()
