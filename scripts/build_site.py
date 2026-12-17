#!/usr/bin/env python3
"""Bundle audited CSV/JSON outputs into the static GitHub Pages data file."""

from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read_csv(path: Path, numeric: set[str] | None = None) -> list[dict]:
    numeric = numeric or set()
    with path.open("r", encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        for key in numeric:
            if key in row:
                row[key] = float(row[key])
    return rows


def main() -> None:
    payload = {
        "metadata": json.loads(
            (ROOT / "data/source_metadata.json").read_text(encoding="utf-8")
        ),
        "claims": json.loads(
            (ROOT / "data/extracted/paper_claims.json").read_text(encoding="utf-8")
        ),
        "table1": read_csv(ROOT / "data/extracted/table1_vegetation_indices.csv"),
        "table2": read_csv(
            ROOT / "data/extracted/table2_lai_models.csv",
            {
                "r_squared",
                "standard_error",
                "relative_error_pct",
                "rmse",
                "validation_n",
            },
        ),
        "scatter": read_csv(
            ROOT / "data/digitized/lai_scatter_digitized.csv",
            {
                "point_id",
                "measured_lai",
                "predicted_lai",
                "template_score",
                "panel_x_px",
                "panel_y_px",
            },
        ),
        "heatmap": read_csv(
            ROOT / "data/digitized/yield_heatmap_digitized.csv",
            {"value", "gray_level", "gradient_position_px"},
        ),
        "summary": json.loads((ROOT / "results/summary.json").read_text(encoding="utf-8")),
        "audit": json.loads(
            (ROOT / "results/digitization_audit.json").read_text(encoding="utf-8")
        ),
        "validationReport": (ROOT / "results/validation_report.md").read_text(
            encoding="utf-8"
        ),
        "repo": {
            "owner": "Persistentxx",
            "name": "ai4s-maize-uav-lai-yield-repro",
        },
    }
    assert len(payload["scatter"]) == 90
    assert len(payload["heatmap"]) == 40
    output = ROOT / "assets" / "data.js"
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace(
        "</", "<\\/"
    )
    output.write_text(
        f"window.REPRO_DATA={serialized};\n", encoding="utf-8", newline="\n"
    )
    print(f"Wrote {output} ({output.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
