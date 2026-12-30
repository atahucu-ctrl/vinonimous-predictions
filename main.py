#!/usr/bin/env python3
"""Entrypoint: copy PREDICTED.json /bot -> /output bila ada, lalu jalankan bot."""
import os, shutil, sys

for src in ("/bot/PREDICTED.json", "PREDICTED.json"):
    if os.path.exists(src):
        os.makedirs("/output", exist_ok=True)
        try:
            shutil.copyfile(src, "/output/PREDICTED.json")
            print(f"copied {src} -> /output/PREDICTED.json", flush=True)
        except Exception as e:
            print(f"copy failed: {e}", flush=True)
        break

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "python"))
import main as bot  # noqa: E402
bot.run()
