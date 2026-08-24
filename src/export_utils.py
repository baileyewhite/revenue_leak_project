from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED


def list_files_in_directory(directory):
    directory = Path(directory)

    if not directory.exists():
        return []

    return sorted(
        path
        for path in directory.iterdir()
        if path.is_file()
    )


def build_zip_bytes(file_paths, root_dir=None):
    zip_buffer = BytesIO()

    if root_dir is not None:
        root_dir = Path(root_dir)

    with ZipFile(zip_buffer, "w", ZIP_DEFLATED) as zip_file:
        for file_path in file_paths:
            file_path = Path(file_path)

            if not file_path.exists() or not file_path.is_file():
                continue

            if root_dir is not None:
                try:
                    arcname = file_path.relative_to(root_dir)
                except ValueError:
                    arcname = file_path.name
            else:
                arcname = file_path.name

            zip_file.write(
                file_path,
                arcname=str(arcname).replace("\\", "/")
            )

    zip_buffer.seek(0)
    return zip_buffer.getvalue()