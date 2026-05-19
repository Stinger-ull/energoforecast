"""Export scraped data to CSV, JSON, or Excel."""

import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


def export_data(
    data: list[dict[str, Any]],
    output_path: str,
    fmt: str = "csv",
) -> Path:
    """Export data to the specified format.

    Args:
        data: List of dictionaries to export.
        output_path: File path for the output.
        fmt: Format — 'csv', 'json', or 'excel'.

    Returns:
        Path to the created file.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if fmt == "csv":
        df = pd.DataFrame(data)
        df.to_csv(path, index=False, encoding="utf-8-sig")
    elif fmt == "json":
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    elif fmt == "excel":
        df = pd.DataFrame(data)
        df.to_excel(path, index=False, engine="openpyxl")
    else:
        raise ValueError(f"Unsupported format: {fmt}")

    logger.info("Exported %d records to %s", len(data), path)
    return path
