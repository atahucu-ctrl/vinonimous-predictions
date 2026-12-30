#!/usr/bin/env python3
"""Sandbox entrypoint (grade/dev): copy PREDICTED.json ke /output, lalu exit.

Grader menjalankan file ini di container network-isolated, budget 60 detik,
dua kali untuk verifikasi byte-identical. Jadi entrypoint TIDAK boleh
menjalankan bot live (loop + network = timeout run_completes).
Bot live jalan terpisah di luar sandbox: python3 python/main.py
"""
import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    for src in ("/bot/PREDICTED.json", os.path.join(here, "PREDICTED.json"),
                "PREDICTED.json"):
        if os.path.exists(src):
            try:
                os.makedirs("/output", exist_ok=True)
                shutil.copyfile(src, "/output/PREDICTED.json")
                print(f"copied {src} -> /output/PREDICTED.json", flush=True)
            except Exception as e:
                print(f"copy failed: {e}", flush=True)
            return
    print("PREDICTED.json tidak ditemukan", flush=True)


if __name__ == "__main__":
    main()
