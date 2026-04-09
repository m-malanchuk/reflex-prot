import getpass
import shutil
import subprocess
import textwrap
from os import unlink
from pathlib import Path
from typing import Literal, TypedDict

from info import service_name, version
from utils import print_section
from watcher import watcher

ServiceState = Literal["active", "inactive", "failed", "activating", "deactivating"]
ServiceEnabledState = Literal[
    "enabled",
    "disabled",
    "static",
    "indirect",
    "masked",
    "generated",
    "not-found",
]

ServiceEnableCommand = Literal["enable", "disable"]
ServiceRunCommand = Literal["start", "stop", "restart"]


class ServiceStatusDict(TypedDict):
    installed: bool
    service_state: ServiceState
    service_enabled_state: ServiceEnabledState


class ServiceManager:
    def __init__(self):
        self.service_dir = Path.home() / ".config" / "systemd" / "user"
        self.service_name = service_name
        self.service = self.service_dir / Path(service_name)

        self.watcher = watcher
        self.working_dir = Path(__file__).parent / "watcher.py"
        self.user = getpass.getuser()
        self.version = version

    @property
    def service_status(self) -> ServiceStatusDict:
        return self.check_service_status()

    def check_service_status(self) -> ServiceStatusDict:
        installed = self.service.exists()

        raw_service_state = subprocess.run(
            ["systemctl", "--user", "is-active", self.service_name],
            capture_output=True,
            text=True,
        ).stdout.strip()

        if raw_service_state not in (
            "active",
            "inactive",
            "failed",
            "activating",
            "deactivating",
        ):
            raise ValueError(f"Unknown service state: {raw_service_state}")

        service_state: ServiceState = raw_service_state

        raw_enabled_state = subprocess.run(
            ["systemctl", "--user", "is-enabled", self.service_name],
            capture_output=True,
            text=True,
        ).stdout.strip()

        if raw_enabled_state not in (
            "enabled",
            "disabled",
            "static",
            "indirect",
            "masked",
            "generated",
            "not-found",
        ):
            raise ValueError(f"Unknown enabled state: {raw_enabled_state}")

        service_enabled_state: ServiceEnabledState = raw_enabled_state

        status: ServiceStatusDict = {
            "installed": installed,
            "service_state": service_state,
            "service_enabled_state": service_enabled_state,
        }

        return status

    def get_system_python(self) -> str:
        python = shutil.which("python3") or shutil.which("python")
        return python or ""

    def install_python(self) -> str:
        python_path = self.get_system_python()

        if not python_path:
            result = subprocess.run(
                ["yay", "-S", "--noconfirm", "python"],
            )

            if result.returncode != 0:
                print("Error installing python via yay")
                return ""

            python_path = self.get_system_python()

            if not python_path:
                print("Python not found even after installation. Try manually!")
                return ""

        return python_path

    def generate_service(self, python_path):
        content = textwrap.dedent(f"""\
    [Unit]
    Description=Sync watcher v{self.version}

    [Service]
    ExecStart="{python_path}" "{self.working_dir}"
    Restart=always
    User={self.user}

    [Install]
    WantedBy=default.target
    """)
        with open(self.service_name, "w", encoding="utf-8") as f:
            f.write(content)

    def make_service_dir(self) -> None:
        if not Path(self.service_dir).exists():
            with print_section():
                print(f"Creating service directory: {self.service_dir}")
                self.service_dir.mkdir(parents=True)
                print("Directory created!")

    def change_service_status(
        self,
        installed: bool,
        autostart_value: ServiceEnableCommand,
        start_value: ServiceRunCommand,
    ) -> None:
        subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
        subprocess.run(
            ["systemctl", "--user", autostart_value, self.service_name], check=True
        )
        subprocess.run(
            ["systemctl", "--user", start_value, self.service_name], check=True
        )

    def install(self) -> None:
        python_path = self.install_python()
        self.make_service_dir()
        self.generate_service(python_path)
        shutil.copy2(self.service_name, self.service_dir)
        self.change_service_status(
            installed=True, autostart_value="enable", start_value="start"
        )
        unlink(self.service_name)
        print("Service installed successfully")

    def delete(self) -> None:
        self.change_service_status(
            installed=False, autostart_value="disable", start_value="stop"
        )
        self.service.unlink()
        print("Service removed successfully")

    def start(self) -> None:
        current_autostart_state = self.service_status["service_enabled_state"]
        autostart_value: ServiceEnableCommand = (
            "enable" if current_autostart_state == "enabled" else "disable"
        )
        self.change_service_status(
            installed=True, autostart_value=autostart_value, start_value="start"
        )

    def stop(self) -> None:
        current_autostart_state = self.service_status["service_enabled_state"]
        autostart_value: ServiceEnableCommand = (
            "enable" if current_autostart_state == "enabled" else "disable"
        )
        self.change_service_status(
            installed=True, autostart_value=autostart_value, start_value="stop"
        )

    def enable_autostart(self):
        self.change_service_status(
            installed=True, autostart_value="enable", start_value="start"
        )

    def disable_autostart(self):
        self.change_service_status(
            installed=True, autostart_value="disable", start_value="start"
        )

    def restart(self):
        current_autostart_state = self.service_status["service_enabled_state"]
        autostart_value: ServiceEnableCommand = (
            "enable" if current_autostart_state == "enabled" else "disable"
        )
        self.change_service_status(
            installed=True, autostart_value=autostart_value, start_value="restart"
        )


service_manager = ServiceManager()
