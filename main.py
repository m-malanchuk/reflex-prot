from config import CONFIG_PATH, config_manager
from menu import main_menu


def main() -> None:
    if CONFIG_PATH.exists():
        main_menu()
    else:
        config_manager.add_entry()


if __name__ == "__main__":
    main()
