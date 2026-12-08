import json
from pathlib import Path

from env_utils import first_env, load_env_file

PROJECT_DIR = Path(__file__).parent
DEPLOYMENT_PATH = PROJECT_DIR / "deployment.json"

load_env_file(PROJECT_DIR / ".env")

APP_TITLE = "Sistem Verifikasi Ijazah"


def _read_deployment():
    try:
        with open(DEPLOYMENT_PATH, "r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError):
        return {}


_deployment = _read_deployment()

try:
    EXPECTED_CHAIN_ID = int(_deployment.get("chainId", 31337))
except (TypeError, ValueError):
    EXPECTED_CHAIN_ID = 31337

if EXPECTED_CHAIN_ID == 11155111:
    RPC_URL = first_env("RPC_URL", "SEPOLIA_RPC_URL", default="http://127.0.0.1:8545")
else:
    RPC_URL = first_env("RPC_URL", default="http://127.0.0.1:8545")

CONTRACT_ADDRESS = _deployment.get("address", "")

ABI_PATH = (
    PROJECT_DIR
    / "artifacts"
    / "contracts"
    / "SistemVerifikasiIjazah.sol"
    / "SistemVerifikasiIjazah.json"
)
