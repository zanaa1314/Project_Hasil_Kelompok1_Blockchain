"""Utilitas kecil untuk membaca file .env tanpa dependensi tambahan."""

import os
from pathlib import Path

# Key yang benar-benar dimuat dari file .env pada proses ini. Dipakai untuk
# membedakan sumber konfigurasi saat menampilkan diagnosa.
_ENV_FILE_KEYS = set()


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
            _ENV_FILE_KEYS.add(key)


def env_file_keys():
    """Nama key yang dimuat dari file .env, tanpa menampilkan nilainya."""
    return frozenset(_ENV_FILE_KEYS)


def first_env(*names, default=""):
    """Kembalikan nilai environment pertama yang tidak kosong."""
    for name in names:
        value = os.getenv(name, "").strip()
        if value:
            return value
    return default


def first_setting_with_source(*names, secrets=None, default=""):
    """Seperti ``first_setting``, tetapi juga mengembalikan sumber nilainya.

    Sumber yang dikembalikan: ``streamlit secrets``, ``environment``,
    ``.env``, atau ``default``. Nilai tidak pernah ditampilkan di UI.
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
                    return value, "streamlit secrets"

        value = os.getenv(name, "").strip()
        if value:
            return value, ".env" if name in _ENV_FILE_KEYS else "environment"
    return default, "default"


def first_setting(*names, secrets=None, default=""):
    """Kembalikan setting pertama dari Streamlit secrets atau environment.

    Streamlit Community Cloud menyimpan konfigurasi pada ``st.secrets``,
    sedangkan pengembangan lokal biasanya memakai ``.env``/environment.
    Urutan prioritas: secrets, lalu environment, lalu nilai default.
    """
    value, _source = first_setting_with_source(
        *names, secrets=secrets, default=default
    )
    return value
