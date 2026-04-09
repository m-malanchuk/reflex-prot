from pathlib import Path
from typing import Literal

from inotify_simple import INotify, flags

from config import config_manager
from sync import make_copy_with_backup, copy_any

IMPORTANT_FLAGS = {
    flags.MODIFY,
    flags.CLOSE_WRITE,
    flags.CREATE,
    flags.DELETE,
    flags.MOVED_FROM,
    flags.MOVED_TO,
}

WATCH_MASK = (
    flags.CLOSE_WRITE | flags.CREATE | flags.DELETE | flags.MOVED_FROM | flags.MOVED_TO
)

WatcherSourceType = Literal["file", "dir"]


class Watcher:
    def __init__(self):
        self.inotify = INotify()
        self.config = config_manager.config

        # Словарь для отслеживаемых директорий
        # {wd: entry}
        self.watched_dir: dict[int, dict] = {}
        # Обратный словарь директории в номер вотчера
        # {Path: wd}
        self.dir_to_wd: dict[Path, int] = {}

    def make_watcher_entry(
        self,
        entry_name: str,
        directory: Path,
        targets: set,
        dst: Path,
        source_type: WatcherSourceType,
    ) -> dict:
        return {
            "entry_name": entry_name,
            "dir": directory,
            "targets": targets,
            "dst": dst,
            "type": source_type,
        }

    def add_targets_as_dir(
        self, source_root: Path, dst_root: Path, entry_name: str
    ) -> None:
        if source_root not in self.dir_to_wd:
            wd = self.inotify.add_watch(str(source_root), WATCH_MASK)
            self.watched_dir[wd] = self.make_watcher_entry(
                entry_name, source_root, set(), dst_root, "dir"
            )

            self.dir_to_wd[source_root] = wd

            for path in source_root.rglob("*"):
                if path.is_dir() and path not in self.dir_to_wd:
                    rel_path = path.relative_to(source_root)
                    sub_dst = dst_root / rel_path
                    wd = self.inotify.add_watch(str(path), WATCH_MASK)
                    self.watched_dir[wd] = self.make_watcher_entry(
                        entry_name, path, set(), sub_dst, "dir"
                    )
                    self.dir_to_wd[path] = wd

        else:
            print(f"Folder {source_root} and its subfolders are already being watched!")

    def add_target_as_file(
        self, watch_dir: Path, target_name: str, dst: Path, entry_name: str
    ) -> None:
        if watch_dir not in self.dir_to_wd:
            wd = self.inotify.add_watch(str(watch_dir), WATCH_MASK)
            self.watched_dir[wd] = self.make_watcher_entry(
                entry_name, watch_dir, {target_name}, dst, "file"
            )
            self.dir_to_wd[watch_dir] = wd
        else:
            wd = self.dir_to_wd[watch_dir]
            if target_name not in self.watched_dir[wd]["targets"]:
                self.watched_dir[wd]["targets"].add(target_name)
            else:
                print(f"{target_name} in folder {watch_dir} is already being watched!")

    def create_watcher(self) -> None:
        for entry_name, value in self.config.items():
            if value["status"] != "enabled":
                continue

            source = Path(value["source"])
            root_dst = Path(value["target"])

            if source.is_file():
                watch_dir = source.parent
                target_name = source.name
                self.add_target_as_file(watch_dir, target_name, root_dst, entry_name)
            elif source.is_dir():
                watch_dir = Path(source)
                dst = root_dst / source.name
                self.add_targets_as_dir(watch_dir, dst, entry_name)

    def add_watcher(self, new_entry: str | Path, root_dst: str | Path) -> None:
        source = Path(new_entry)
        target_name = source.name
        entry_name = str(source)

        dst = Path(root_dst) if source.is_file() else Path(root_dst) / source.name

        if source.is_file():
            for value in self.watched_dir.values():
                if value["dir"] == source.parent and None in value["targets"]:
                    return

            self.add_target_as_file(
                watch_dir=source.parent,
                target_name=target_name,
                dst=dst,
                entry_name=entry_name,
            )

            config_manager.add_config_entry(
                entry_name=entry_name,
                source=str(source),
                target=str(dst),
            )
            return

        elif source.is_dir():
            self.add_targets_as_dir(
                source_root=source,
                dst_root=dst,
                entry_name=entry_name,
            )

            config_manager.add_config_entry(
                entry_name=entry_name,
                source=str(source),
                target=str(dst),
            )

    def handle_delete(self, wd: int, target: str | None) -> None:
        entry = self.watched_dir.get(wd)
        if entry is None:
            return

        entry_name = entry["entry_name"]
        source_dir = entry["dir"]
        targets = entry["targets"]
        source_type = entry["type"]

        if source_type == "dir":
            if not source_dir.exists():
                del self.dir_to_wd[source_dir]
                del self.watched_dir[wd]
                del self.config[entry_name]
                config_manager.save(self.config)
            return

        if source_type == "file" and len(targets) > 1:
            targets.discard(target)
            config_manager.save(self.config)
            return

        del self.dir_to_wd[source_dir]
        del self.watched_dir[wd]
        del self.config[entry_name]
        config_manager.save(self.config)

    def start(self) -> None:
        ignored_extensions = {".swp", ".kate-swp", ".tmp", ".part"}
        self.create_watcher()

        while True:
            events = self.inotify.read()
            for event in events:
                wd = event.wd
                name = event.name
                event_flags = flags.from_mask(event.mask)

                if not IMPORTANT_FLAGS.intersection(event_flags):
                    continue

                entry = self.watched_dir.get(wd)
                if entry is None:
                    continue

                entry_name = entry["entry_name"]
                watch_dir = entry["dir"]
                targets = entry["targets"]
                dst = entry["dst"]
                source_type = entry["type"]

                full_path = watch_dir / name if name else watch_dir

                if source_type == "file" and name not in targets:
                    continue
                print(wd, full_path, event_flags, dst)

                if flags.CREATE in event_flags or flags.MOVED_TO in event_flags:
                    if (
                        full_path.suffix in ignored_extensions
                        or full_path.name.startswith(".")
                    ):
                        continue

                    copy_any(src=str(full_path), dst=str(dst))
                    self.add_watcher(new_entry=str(full_path), root_dst=str(dst))
                    print(self.watched_dir)
                    continue
                if flags.DELETE in event_flags or flags.MOVED_FROM in event_flags:
                    make_copy_with_backup(str(full_path), str(dst), entry_name)
                    self.handle_delete(wd, name)
                    continue

                # CLOSE_WRITE
                if flags.CLOSE_WRITE in event_flags:
                    make_copy_with_backup(str(full_path), str(dst), entry_name)


watcher = Watcher()
if __name__ == "__main__":
    watcher.start()
