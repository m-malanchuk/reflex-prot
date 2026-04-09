from __future__ import annotations

import sys

from config import config_manager
from service_manager import service_manager
from utils import print_section
from watcher import watcher


def main_menu() -> None:
    while True:
        current_state = service_manager.service_status
        with print_section():
            if not current_state["installed"]:
                print("1 - Install program")
                print("q - Exit")
                choice = input("Choice: ").strip()
                if choice == "1":
                    service_manager.install()
                elif choice == "q":
                    sys.exit()
                continue
        print("1 - Check status")
        if current_state["service_state"] == "active":
            print("2 - Disable sync")
        elif current_state["service_state"] == "inactive":
            print("2 - Enable sync")
        if current_state["service_enabled_state"] == "enabled":
            print("3 - Disable autostart")
        elif current_state["service_enabled_state"] == "disabled":
            print("3 - Enable autostart")
        print("4 - Sync all")
        print("5 - Configuration menu")
        print("6 - Remove program")
        print("q - Exit")
        choice = input("Choice: ").strip()
        if choice == "1":
            status = service_manager.check_service_status()
            print(f"{status}")
        elif choice == "2":
            if current_state["service_state"] == "active":
                with print_section():
                    service_manager.stop()
                    print("Service stopped")
            elif current_state["service_state"] == "inactive":
                with print_section():
                    service_manager.start()
                    print("Service started")
        elif choice == "3":
            if current_state["service_enabled_state"] == "enabled":
                with print_section():
                    service_manager.disable_autostart()
                    print("Autostart disabled")
            elif current_state["service_enabled_state"] == "disabled":
                with print_section():
                    service_manager.enable_autostart()
                    print("Autostart enabled")
        elif choice == "4":
            with print_section():
                print("Syncing...")
                watcher.start()
        elif choice == "5":
            config_menu()
        elif choice == "6":
            with print_section():
                print("Are you sure you want to remove the program?")
                print("1 - Remove")
                print("2 - Cancel")
                choice = input("Choice: ").strip()
                if choice == "1":
                    service_manager.delete()
                    print("Program removed successfully")
                continue
        elif choice == "q":
            sys.exit()
        else:
            print("Invalid input")


def config_menu() -> None:
    while True:
        with print_section():
            print("1 - All entries")
            print("2 - Add entry")
            print("3 - Clear config")
            print("4 - Main menu")
            print("q - Exit")

            choice = input("Choice: ").strip()
            if choice == "1":
                with print_section():
                    entries = config_manager.get_entry_name_list_by_value(
                        all_field=True
                    )
                    for index, entry in entries.items():
                        print(f"{index} - {entry}")
            elif choice == "2":
                config_manager.add_entry()
            elif choice == "3":
                config_manager.clear()
            elif choice == "4":
                main_menu()
            elif choice == "q":
                sys.exit()
