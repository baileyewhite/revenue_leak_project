import shutil
import json
import uuid
from datetime import datetime
from pathlib import Path
from path_utils import ensure_path_inside_directory

import config

def save_input_snapshot(input_path, run_dir, file_name="source_input.csv"):
    input_path = Path(input_path)
    run_dir = Path(run_dir)

    snapshot_path = run_dir / file_name
    snapshot_path = ensure_path_inside_directory(snapshot_path, run_dir)

    shutil.copy2(input_path, snapshot_path)

    return snapshot_path

def create_run_id():
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    short_id = uuid.uuid4().hex[:6]

    return f"{timestamp}_{short_id}"

def create_run_output_dir():
    run_id = create_run_id()
    run_dir = config.RUNS_DIR / run_id

    run_dir.mkdir(parents=True, exist_ok=False)

    return run_id, run_dir

def list_run_history():
    if not config.RUNS_DIR.exists():
        return []

    run_metadata = []

    metadata_paths = sorted(
        config.RUNS_DIR.glob("*/run_metadata.json"),
        reverse=True
    )

    for metadata_path in metadata_paths:
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue

        metadata["run_id"] = metadata.get("run_id", metadata_path.parent.name)
        metadata["run_dir"] = str(metadata_path.parent)

        run_metadata.append(metadata)

    return run_metadata