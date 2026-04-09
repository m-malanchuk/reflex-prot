from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Literal, TypedDict

import tomli_w

from utils import ask, print_section, is_not_empty


class Job(TypedDict):
    source: str
    target: str
    status: str


Config = dict[str, Job]
CONFIG_PATH: Path = Path(__file__).parent / "config.toml"


class ConfigManager:
    def __init__(self):
        self.config = self.load()
        self.normalize()
        self.validate_sources()
        self.save(self.config)

    def load(self) -> Config:
        if not CONFIG_PATH.exists():
            return {}

        with open(CONFIG_PATH, "rb") as f:
            config: Config = tomllib.load(f)
        return config

    def make_config_entry(
        self, entry_name: str, source: str, target: str, status: str
    ) -> dict[str, Job]:
        return {
            entry_name: {
                "source": source,
                "target": target,
                "status": status,
            }
        }

    def add_config_entry(self, entry_name: str, source: str, target: str) -> None:
        new_entry = self.make_config_entry(entry_name, source, target, "enabled")
        self.config.update(new_entry)
        self.save(self.config)

    def add_entry(self) -> None:
        with print_section():
            while True:
                entry_name = ask("Название:")
                if not is_not_empty(entry_name):
                    print("String is empty. Try again")
                    continue
                if not self.entry_name_validation(entry_name):
                    print("Name already exists. Choose another one")
                    continue
                break

            while True:
                source = ask("Откуда копировать?")
                if not is_not_empty(source):
                    print("String is empty. Try again")
                    continue
                break
            while True:
                target = ask("Куда вставить?")
                if not is_not_empty(target):
                    print("String is empty. Try again")
                    continue
                if not self.target_destination_validation(source, entry_name):
                    print(
                        "File or folder with this name is already being synced to this folder. Choose another name"
                    )
                    continue
                break

            self.create(entry_name, source, target)

    def make_toml_structure(
        self, entry_name: str, source: str, target: str
    ) -> dict[str, Job]:
        data = self.make_config_entry(entry_name, source, target, "enabled")
        return data

    def entry_name_validation(self, entry_name: str) -> bool:
        return entry_name not in self.config

    def target_destination_validation(self, source: str, target: str) -> bool:
        source_filename = Path(source).name
        target_path = Path(target) / source_filename
        return not target_path.exists()

    def save(self, data: Config) -> None:
        with open(CONFIG_PATH, "wb") as f:
            tomli_w.dump(data, f)

    def clear(self) -> None:
        if CONFIG_PATH.exists():
            CONFIG_PATH.unlink()

    def create(self, entry_name: str, source: str, target: str) -> None:
        data = self.make_toml_structure(entry_name, source, target)
        self.config.update(data)
        self.save(self.config)

    def edit_value(
        self,
        entry_name: str,
        field: Literal["source", "target", "status", "all"],
        new_value: str,
    ) -> None:

        if entry_name not in self.config:
            print(f"{entry_name} - does not exist")

        if field not in self.config[entry_name]:
            print(f"Field {field} not found")

        self.config[entry_name][field] = str(new_value)
        self.save(self.config)

    def normalize(self) -> Config:
        enabled = {
            name: Path(value["source"]).resolve()
            for name, value in self.config.items()
            if value.get("status") == "enabled"
        }

        dirs = {name: path for name, path in enabled.items() if path.is_dir()}

        to_delete = set()

        for file_name, file_path in enabled.items():
            if not file_path.is_file():
                continue

            for dir_name, dir_path in dirs.items():
                if file_name == dir_name:
                    continue

                try:
                    file_path.relative_to(dir_path)
                    to_delete.add(file_name)
                    break
                except ValueError:
                    pass

        for name in to_delete:
            del self.config[name]

        return self.config

    def validate_sources(self) -> Config:
        to_delete = set()
        for entry_name, value in self.config.items():
            if not Path(value["source"]).exists():
                to_delete.add(entry_name)
        for name in to_delete:
            del self.config[name]
        return self.config

    def get_entry_name_list_by_value(
        self,
        all_field: bool,
        field: Literal["source", "target"] | None = None,
        filtered_value: str | None = None,
    ) -> dict[int, str]:
        if all_field:
            return {i: entry_name for i, entry_name in enumerate(self.config, start=1)}
        else:
            assert field is not None and filtered_value is not None
            filtered = [
                entry_name
                for entry_name, value in self.config.items()
                if value[field] == filtered_value
            ]
            return {i: entry_name for i, entry_name in enumerate(filtered)}

    def get_entry(self, entry_name: str) -> Job:
        return self.config[entry_name]

    def disable_entry(self, disabled_entry: str) -> None:
        self.edit_value(disabled_entry, "status", "disabled")

    def activate_entry(self, disabled_entry: str) -> None:
        self.edit_value(disabled_entry, "status", "disabled")


config_manager = ConfigManager()
