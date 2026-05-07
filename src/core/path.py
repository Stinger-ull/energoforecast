from dataclasses import dataclass
from pathlib import Path


@dataclass
class AppPaths:
    base_dir: Path
    data_dir: Path
    raw_data_dir: Path
    processed_data_dir: Path
    artifacts_dir: Path
    models_dir: Path
    reports_dir: Path
    tools_dir: Path

    @classmethod
    def make(cls) -> "AppPaths":
        """
        Создаёт объект путей приложения относительно корня проекта.
        Предполагается, что файл находится в src/core/path.py
        """
        base_dir = Path(__file__).resolve().parents[2]

        data_dir = base_dir / "data"
        raw_data_dir = data_dir / "raw"
        processed_data_dir = data_dir / "processed"

        artifacts_dir = base_dir / "artifacts"
        models_dir = artifacts_dir / "models"
        reports_dir = artifacts_dir / "reports"

        tools_dir = base_dir / "tools"

        # Автоматически создаём нужные папки, если их нет
        for folder in [
            data_dir,
            raw_data_dir,
            processed_data_dir,
            artifacts_dir,
            models_dir,
            reports_dir,
            tools_dir,
        ]:
            folder.mkdir(parents=True, exist_ok=True)

        return cls(
            base_dir=base_dir,
            data_dir=data_dir,
            raw_data_dir=raw_data_dir,
            processed_data_dir=processed_data_dir,
            artifacts_dir=artifacts_dir,
            models_dir=models_dir,
            reports_dir=reports_dir,
            tools_dir=tools_dir,
        )