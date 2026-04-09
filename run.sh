#!/bin/bash
cd "$(dirname "$0")"
pip install -q inotify-simple tomli-w
python3 main.py