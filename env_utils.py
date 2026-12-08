"""Utilitas kecil untuk membaca file .env tanpa dependensi tambahan."""

import os
from pathlib import Path


def load_env_file(path, override=False):
    """Muat pasangan KEY=VALUE dari file .env ke os.environ.

    Format yang didukung: komentar (#), baris kosong, awalan ``export``,
    serta nilai yang dibungkus tanda kutip tunggal atau ganda.
    """
    env_path = Path(path)
    if not env_path.is_file():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue

        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]

        if override or key not in os.environ:
            os.environ[key] = value


def first_env(*names, default=""):
    """Kembalikan nilai environment pertama yang tidak kosong."""
    for name in names:
        value = os.getenv(name, "").strip()
        if value:
            return value
    return default


def first_setting(*names, secrets=None, default=""):
    """Kembalikan setting pertama dari Streamlit secrets atau environment.

    Streamlit Community Cloud menyimpan konfigurasi pada ``st.secrets``,
    sedangkan pengembangan lokal biasanya memakai ``.env``/environment.
    Urutan prioritas: secrets, lalu environment, lalu nilai default.
    """
    for name in names:
        if secrets is not None:
            try:
                value = secrets[name]
            except Exception:
                value = ""
            if value is not None:
                value = str(value).strip()
                if value:
                    return value

        value = os.getenv(name, "").strip()
        if value:
            return value
    return default
