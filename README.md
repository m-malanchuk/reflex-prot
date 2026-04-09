# Reflex

A lightweight file synchronization tool for Linux. Reflex watches your files and directories using inotify and
automatically syncs changes to a target location in real time. It runs as a systemd user service, so it starts with your
session and works silently in the background.

## How it works

Reflex uses inotify to watch source paths for changes — file creation, modification, deletion, and moves. When a change
is detected, it syncs the file to the configured target. Before overwriting anything, it creates a backup archive in the
target directory, so nothing gets lost.

Configuration is stored in a `config.toml` file. Each entry has a source path, a target path, and a status (`enabled` or
`disabled`). Entries pointing to files inside an already-watched directory are automatically deduplicated, and entries
whose source no longer exists are cleaned up on startup.

## Requirements

- Linux with systemd
- Python 3.11+

## Installation

```bash
git clone https://github.com/m-malanchuk/reflex-prot
cd reflex
pip install inotify-simple tomli-w
python3 main.py
```

On first launch, if the service isn't installed yet, the menu will prompt you to install it. This registers a systemd
user service that starts automatically with your session.

## Usage

Reflex is controlled through an interactive CLI menu.

**Main menu:**

- Check current service status
- Start / stop synchronization
- Enable / disable autostart
- Manually sync all entries
- Open configuration menu
- Uninstall the service

**Configuration menu:**

- View all entries, active entries, or disabled entries
- Add a new sync entry
- Clear all configuration

## Configuration

`config.toml` lives in the project directory and is managed automatically through the menu. You can also edit it
manually:

```toml
[photos]
source = "/home/user/photos"
target = "/mnt/backup/photos"
status = "enabled"

[notes]
source = "/home/user/notes/todo.md"
target = "/mnt/backup/notes"
status = "disabled"
```

## Manual service control

```bash
systemctl --user status reflex.service
systemctl --user start reflex.service
systemctl --user stop reflex.service
systemctl --user enable reflex.service
systemctl --user disable reflex.service
```