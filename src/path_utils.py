from pathlib import Path

import config


def resolve_project_relative_path(path):
    path = Path(path)

    if path.is_absolute():
        return path.resolve()

    return (config.BASE_DIR / path).resolve()


def resolve_input_csv_path(path):
    resolved_path = resolve_project_relative_path(path)

    if not resolved_path.exists():
        raise FileNotFoundError(resolved_path)

    if resolved_path.is_dir():
        raise ValueError(f"Input path points to a folder, not a CSV file: {resolved_path}")

    if resolved_path.suffix.lower() != ".csv":
        raise ValueError(f"Input file must be a CSV file: {resolved_path}")

    return resolved_path


def ensure_path_inside_directory(path, parent_directory):
    resolved_path = Path(path).resolve()
    resolved_parent = Path(parent_directory).resolve()

    if not resolved_path.is_relative_to(resolved_parent):
        raise ValueError(
            f"Unsafe path detected. Expected path inside {resolved_parent}, got {resolved_path}"
        )

    return resolved_path


def safe_output_path(file_name, output_dir=None):
    file_name = Path(file_name).name

    if output_dir is None:
        output_dir = config.OUTPUT_DIR
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / file_name

    return ensure_path_inside_directory(output_path, output_dir)