import shutil
from datetime import datetime
from pathlib import Path

from config import config_manager
from utils import print_section


def copy_any(src: str, dst: str) -> None:
    src_path = Path(src)
    dst_path = Path(dst)

    dst_path.mkdir(parents=True, exist_ok=True)

    if src_path.is_file():
        shutil.copy2(src_path, dst_path)
    elif src_path.is_dir():
        shutil.copytree(src_path, dst_path / src_path.name, dirs_exist_ok=True)


def make_backup(src: str, backup_dir: str, entry_name: str) -> None:

    src_path = Path(src)
    backup_path = Path(backup_dir)

    prev_sync_file = backup_path / src_path.name
    if prev_sync_file.exists():
        backup_path = backup_path / "backups" / f"{entry_name}"
        backup_path.mkdir(parents=True, exist_ok=True)

        date_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        shutil.make_archive(
            str(backup_path / f"{prev_sync_file.name}_{date_str}"),
            "zip",
            root_dir=prev_sync_file.parent,
            base_dir=prev_sync_file.name,
        )


def make_copy_with_backup(src: str, dst: str, entry_name: str) -> None:
    make_backup(src, dst, entry_name)
    copy_any(src, dst)


def sync() -> None:
    config = config_manager.load()

    no_status: list[str] = []
    disabled: list[str] = []
    enabled: list[str] = []

    for key, value in config.items():
        if "status" not in value or value["status"] not in ("enabled", "disabled"):
            no_status.append(key)
        elif value["status"] == "disabled":
            disabled.append(key)
        elif value["status"] == "enabled":
            enabled.append(key)

    with print_section():
        for key in no_status:
            print("Status error. Check config manually.")
            print(f"{key}, status:{config[key].get('status', 'missing')}")

    with print_section():
        for key in disabled:
            print("Sync disabled for:")
            print(f"{key}")

    with print_section():
        for key in enabled:
            value = config[key]
            make_copy_with_backup(value["source"], value["target"], key)
        print("All files synced successfully")
