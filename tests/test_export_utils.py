from io import BytesIO
from zipfile import ZipFile

from export_utils import build_zip_bytes, list_files_in_directory


def test_build_zip_bytes_includes_files(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()

    csv_path = run_dir / "combined_revenue_leak_report.csv"
    txt_path = run_dir / "executive_summary.txt"

    csv_path.write_text("claim_id,total_balance\nC1,100.00\n", encoding="utf-8")
    txt_path.write_text("Executive Summary", encoding="utf-8")

    zip_bytes = build_zip_bytes(
        [csv_path, txt_path],
        root_dir=run_dir
    )

    with ZipFile(BytesIO(zip_bytes), "r") as zip_file:
        assert sorted(zip_file.namelist()) == [
            "combined_revenue_leak_report.csv",
            "executive_summary.txt",
        ]

        assert zip_file.read("executive_summary.txt").decode("utf-8") == "Executive Summary"


def test_list_files_in_directory_ignores_folders(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()

    file_path = run_dir / "run_metadata.json"
    folder_path = run_dir / "nested"

    file_path.write_text("{}", encoding="utf-8")
    folder_path.mkdir()

    files = list_files_in_directory(run_dir)

    assert files == [file_path]


def test_list_files_in_directory_returns_empty_list_for_missing_folder(tmp_path):
    missing_dir = tmp_path / "missing"

    assert list_files_in_directory(missing_dir) == []