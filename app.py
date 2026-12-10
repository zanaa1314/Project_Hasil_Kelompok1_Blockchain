import json
import hashlib
import re
from pathlib import Path
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape
from urllib.parse import quote, urlsplit, urlunsplit

import streamlit as st
import streamlit.components.v2 as components
from web3 import Web3

from env_utils import first_setting, first_setting_with_source, load_env_file

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)

# QR Code is optional. Install with: pip install qrcode[pil]
try:
    import qrcode
    QR_AVAILABLE = True
except ImportError:
    QR_AVAILABLE = False


# =========================================================
# 1. KONFIGURASI APLIKASI
# =========================================================

st.set_page_config(
    page_title="Verifikasi Ijazah Akademik",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Konfigurasi dibaca dari Streamlit secrets, environment variable, lalu .env.
# File .env dan .streamlit/secrets.toml tidak di-commit (lihat .gitignore).
PROJECT_DIR = Path(__file__).parent
DEPLOYMENT_PATH = PROJECT_DIR / "deployment.json"
ARTIFACT_PATH = (
    PROJECT_DIR
    / "artifacts"
    / "contracts"
    / "SistemVerifikasiIjazah.sol"
    / "SistemVerifikasiIjazah.json"
)
# artifacts/ di-gitignore. contracts/contract.json adalah salinan ABI yang
# di-commit agar aplikasi tetap jalan di Streamlit Community Cloud.
ABI_FALLBACK_PATH = PROJECT_DIR / "contracts" / "contract.json"

load_env_file(PROJECT_DIR / ".env")


def _setting(*names, default=""):
    return first_setting(*names, secrets=st.secrets, default=default)


def _setting_with_source(*names, default=""):
    return first_setting_with_source(
        *names, secrets=st.secrets, default=default
    )


def _secret_key_names():
    """Nama key pada Streamlit secrets, tanpa menampilkan nilainya."""
    try:
        return sorted(str(name) for name in st.secrets.keys())
    except Exception:
        return []


def _show_config_help():
    """Tampilkan petunjuk lokasi konfigurasi saat RPC belum terbaca."""
    with st.expander("Bantuan konfigurasi RPC"):
        st.markdown(
            "**Aplikasi online (Streamlit Community Cloud)** — buka "
            "*Manage app* → *Settings* → *Secrets*, isi baris berikut, klik "
            "**Save**, lalu **Reboot app**:"
        )
        st.code(
            'SEPOLIA_RPC_URL = "https://eth-sepolia.g.alchemy.com/v2/API_KEY"',
            language="toml",
        )
        st.markdown(
            "**Komputer sendiri** — isi `SEPOLIA_RPC_URL=...` pada file "
            "`.env` di folder project, lalu jalankan ulang "
            "`uv run streamlit run app.py`."
        )
        st.write(
            "File `.env` terdeteksi:",
            (PROJECT_DIR / ".env").is_file(),
        )
        st.write(
            "Nama key pada Streamlit secrets:",
            _secret_key_names() or "belum ada",
        )
        st.write("chainId pada `deployment.json`:", DEPLOYMENT_CHAIN_ID)
        st.caption(
            "File `.env` tidak ikut ter-upload ke Streamlit Cloud karena "
            "di-gitignore. Nilai key sengaja tidak ditampilkan."
        )


def _mask_rpc_url(url):
    """Sembunyikan API key pada URL RPC sebelum ditampilkan ke pengguna."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return "RPC terkonfigurasi"

    if not parts.scheme or not parts.netloc:
        return "RPC terkonfigurasi"

    segments = [segment for segment in parts.path.split("/") if segment]
    if segments:
        segments[-1] = "***"

    netloc = parts.netloc
    if "@" in netloc:
        netloc = "***@" + netloc.rsplit("@", 1)[1]

    return urlunsplit(
        (
            parts.scheme,
            netloc,
            "/" + "/".join(segments) if segments else "",
            "***" if parts.query else "",
            "",
        )
    )


def _read_deployment_file():
    try:
        with open(DEPLOYMENT_PATH, "r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError):
        return None


_deployment_file = _read_deployment_file()

# deployment.json menjadi sumber kebenaran untuk jaringan dan alamat kontrak.
try:
    DEPLOYMENT_CHAIN_ID = int(_deployment_file.get("chainId"))
except (AttributeError, TypeError, ValueError):
    DEPLOYMENT_CHAIN_ID = None

# RPC dipilih otomatis sesuai jaringan pada deployment.json.
if DEPLOYMENT_CHAIN_ID == 11155111:
    RPC_URL, RPC_SOURCE = _setting_with_source("RPC_URL", "SEPOLIA_RPC_URL")
else:
    RPC_URL, RPC_SOURCE = _setting_with_source(
        "RPC_URL", default="http://127.0.0.1:8545"
    )

RPC_SOURCE_LABEL = {
    "streamlit secrets": "Streamlit secrets",
    ".env": "file .env",
    "environment": "environment variable",
    "default": "default lokal",
}.get(RPC_SOURCE, RPC_SOURCE)

# ADMIN_PRIVATE_KEY adalah nama utama; DEPLOYER_PRIVATE_KEY dipakai sebagai
# fallback agar konfigurasi deployment yang sudah ada tetap kompatibel.
ADMIN_PRIVATE_KEY = _setting("ADMIN_PRIVATE_KEY", "DEPLOYER_PRIVATE_KEY")

# Opsional: batasi pencarian event mulai block tertentu (penting di Sepolia).
EVENT_FROM_BLOCK = 0
if isinstance(_deployment_file, dict):
    try:
        EVENT_FROM_BLOCK = int(_deployment_file.get("deploymentBlock") or 0)
    except (TypeError, ValueError):
        EVENT_FROM_BLOCK = 0
try:
    EVENT_FROM_BLOCK = int(
        _setting("EVENT_FROM_BLOCK", default=str(EVENT_FROM_BLOCK))
    )
except ValueError:
    pass

# Opsional: alamat dasar aplikasi untuk QR Code.
APP_BASE_URL = _setting(
    "APP_BASE_URL", default="http://localhost:8501"
).rstrip("/")


# Nomor ijazah dari tautan QR (?verify=IJZ-001) dibuka langsung pada halaman
# verifikasi agar hasilnya tidak perlu diklik manual.
def _query_param(name):
    """Ambil satu nilai query string sebagai teks yang sudah dirapikan."""
    value = st.query_params.get(name, "")
    if isinstance(value, list):
        value = value[0] if value else ""
    return str(value).strip()


QR_VERIFY_NUMBER = _query_param("verify")

# Opsional: override alamat kontrak dari secrets/environment.
CONTRACT_ADDRESS_OVERRIDE = _setting("CONTRACT_ADDRESS")

# Opsional: RPC khusus untuk membaca event (eth_getLogs). Berguna saat RPC
# utama membatasi rentang blok, misalnya Alchemy Free tier (maksimal 10 blok).
LOG_RPC_URL = _setting("LOG_RPC_URL")

# Endpoint publik tanpa API key untuk cadangan pencarian event di Sepolia.
# Beberapa penyedia memangkas histori lama, jadi dicoba berurutan.
PUBLIC_SEPOLIA_LOG_RPCS = (
    "https://sepolia.gateway.tenderly.co",
    "https://rpc.sepolia.ethpandaops.io",
    "https://1rpc.io/sepolia",
    "https://sepolia.rpc.thirdweb.com",
)


def _redact(text):
    """Hapus URL RPC/API key dari pesan error sebelum ditampilkan."""
    message = str(text)
    for url in (LOG_RPC_URL, RPC_URL):
        if url:
            message = message.replace(url, _mask_rpc_url(url))
    return message


if not RPC_URL:
    st.error(
        "RPC URL belum diatur. Isi `SEPOLIA_RPC_URL` (atau `RPC_URL`) pada "
        "Streamlit Secrets jika aplikasi berjalan online, atau pada file "
        "`.env` jika dijalankan di komputer sendiri."
    )
    _show_config_help()
    st.stop()

NAVY = "#081426"
NAVY_2 = "#0D1D33"
PANEL = "#112640"
CYAN = "#20C7E8"
CYAN_LIGHT = "#8BEAFF"
TEXT = "#EAF4FF"
MUTED = "#9CB2C9"
GREEN = "#20C997"
RED = "#FF647C"
GOLD = "#F4C76B"

st.markdown(
    f"""
    <style>
    .stApp {{
        background: linear-gradient(135deg, {NAVY} 0%, #0B1B30 55%, #102641 100%);
        color: {TEXT};
    }}
    [data-testid="stSidebar"] {{
        background: #071326;
        border-right: 1px solid #1C3855;
    }}
    [data-testid="stSidebar"] * {{ color: {TEXT}; }}
    /* Navigasi sidebar */
    [data-testid="stSidebar"] [data-testid="stRadioGroup"] {{
        gap: 6px;
        min-height: 0;
    }}
    [data-testid="stSidebar"] [data-testid="stRadioOption"] {{
        position: relative;
        padding: 9px 26px 9px 14px;
        border: 1px solid transparent;
        border-radius: 11px;
        background: rgba(255, 255, 255, 0.015);
        transition: background .16s ease, border-color .16s ease,
            transform .16s ease;
    }}
    [data-testid="stSidebar"] [data-testid="stRadioOption"]:hover {{
        background: #102943;
        border-color: #214361;
        transform: translateX(2px);
    }}
    /* Sembunyikan bulatan radio; ikon pada teks menjadi penanda menu. */
    [data-testid="stSidebar"] [data-testid="stRadioOption"]
        > div > div:first-child:not(:has(p)) {{
        display: none;
    }}
    [data-testid="stSidebar"] [data-testid="stRadioOption"] p {{
        margin: 0;
        font-size: 0.86rem;
        font-weight: 600;
        letter-spacing: .2px;
        color: #B9CEDF;
    }}
    [data-testid="stSidebar"] [data-testid="stRadioOption"] p::first-letter {{
        color: {CYAN};
        font-size: 1rem;
    }}
    [data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] {{
        background: linear-gradient(
            90deg,
            rgba(32, 199, 232, .22),
            rgba(32, 199, 232, .04)
        );
        border-color: rgba(32, 199, 232, .55);
        box-shadow: 0 10px 22px -16px rgba(32, 199, 232, .9);
    }}
    [data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]::before {{
        content: "";
        position: absolute;
        left: 0;
        top: 22%;
        bottom: 22%;
        width: 3px;
        border-radius: 0 3px 3px 0;
        background: {CYAN};
    }}
    [data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p {{
        color: {TEXT};
        font-weight: 700;
    }}
    [data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]::after {{
        content: "›";
        position: absolute;
        right: 12px;
        top: 50%;
        transform: translateY(-50%);
        color: {CYAN_LIGHT};
        font-size: 1.05rem;
        font-weight: 800;
        line-height: 1;
    }}
    h1, h2, h3, h4 {{ color: {TEXT} !important; }}
    p, label, .stMarkdown {{ color: {TEXT}; }}
    [data-testid="stMetric"] {{
        background: linear-gradient(145deg, #122A45, #0D2037);
        border: 1px solid #214361;
        padding: 17px 18px;
        border-radius: 14px;
    }}
    [data-testid="stMetricLabel"] {{ color: {MUTED} !important; }}
    [data-testid="stMetricValue"] {{ color: {CYAN_LIGHT} !important; }}
    div.stButton > button, div.stFormSubmitButton > button {{
        background: {CYAN};
        color: #041323;
        border: 0;
        border-radius: 9px;
        font-weight: 700;
        min-height: 42px;
    }}
    div.stButton > button:hover, div.stFormSubmitButton > button:hover {{
        background: {CYAN_LIGHT};
        color: #041323;
        border: 0;
    }}
    div[data-testid="stTextInput"] input,
    div[data-testid="stNumberInput"] input,
    div[data-testid="stTextArea"] textarea {{
        background: #0B1D32;
        color: {TEXT};
        border: 1px solid #31516F;
        border-radius: 8px;
    }}
    [data-testid="stFileUploader"] {{
        background: #0D2037;
        border: 1px dashed #31516F;
        border-radius: 10px;
        padding: 8px;
    }}
    [data-testid="stDataFrame"] {{
        border: 1px solid #24445F;
        border-radius: 10px;
    }}
    hr {{ border-color: #24445F !important; }}
    .hero {{
        background: linear-gradient(110deg, #102B48, #0D2037);
        border: 1px solid #24506D;
        border-radius: 18px;
        padding: 24px 26px;
        margin-bottom: 18px;
    }}
    .hero-kicker {{
        color: {CYAN};
        font-size: 0.78rem;
        font-weight: 800;
        letter-spacing: 2px;
        text-transform: uppercase;
    }}
    .hero-title {{
        color: {TEXT};
        font-size: 1.85rem;
        font-weight: 800;
        margin: 5px 0;
    }}
    .hero-sub {{
        color: {MUTED};
        margin: 0;
    }}
    .info-card {{
        background: #102640;
        border: 1px solid #24445F;
        border-radius: 13px;
        padding: 16px;
        min-height: 95px;
    }}
    .small-label {{ color: {MUTED}; font-size: 0.82rem; }}
    .small-value {{ color: {CYAN_LIGHT}; font-size: 1.05rem; font-weight: 700; }}
    .status-pill {{
        display: inline-block;
        padding: 5px 11px;
        border-radius: 20px;
        background: #123E3B;
        color: #7CF0C6;
        font-size: 0.82rem;
        font-weight: 700;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


def hero(title, subtitle, kicker="BLOCKCHAIN ACADEMIC CREDENTIAL"):
    st.markdown(
        f"""
        <div class="hero">
          <div class="hero-kicker">{kicker}</div>
          <div class="hero-title">{title}</div>
          <p class="hero-sub">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def info_card(label, value):
    st.markdown(
        f"""
        <div class="info-card">
          <div class="small-label">{label}</div>
          <div class="small-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# 2. KOMPONEN METAMASK (TETAP DIPERTAHANKAN)
# =========================================================

WALLET_HTML = """
<div>
    <button id="connect-wallet" type="button">Hubungkan MetaMask</button>
    <p id="wallet-status">Wallet belum terhubung.</p>
</div>
"""

WALLET_CSS = """
button {
    padding: 0.7rem 1rem;
    border: none;
    border-radius: 8px;
    background: var(--st-primary-color);
    color: white;
    font-weight: 600;
    cursor: pointer;
}
p {
    color: var(--st-text-color);
    overflow-wrap: anywhere;
}
"""

WALLET_JS = """
export default function(component) {
    const { data, parentElement, setStateValue } = component;
    const config = data || {};
    const button = parentElement.querySelector("#connect-wallet");
    const status = parentElement.querySelector("#wallet-status");
    let mounted = true;

    function targetChainHex() {
        return String(config.chainIdHex || "").toLowerCase();
    }

    async function ensureNetwork() {
        if (!window.ethereum) return "";
        const current = await window.ethereum.request({method: "eth_chainId"});
        const target = targetChainHex();
        if (!target || current.toLowerCase() === target) return current;

        status.textContent = "Meminta MetaMask berpindah ke " +
            (config.chainName || "jaringan tujuan") + "...";
        try {
            await window.ethereum.request({
                method: "wallet_switchEthereumChain",
                params: [{chainId: target}]
            });
        } catch (error) {
            if (error.code === 4902 && config.rpcUrl) {
                await window.ethereum.request({
                    method: "wallet_addEthereumChain",
                    params: [{
                        chainId: target,
                        chainName: config.chainName || "Blockchain",
                        nativeCurrency: config.nativeCurrency || {
                            name: "Ether", symbol: "ETH", decimals: 18
                        },
                        rpcUrls: [config.rpcUrl],
                        blockExplorerUrls: config.explorerUrl
                            ? [config.explorerUrl] : []
                    }]
                });
            } else {
                throw error;
            }
        }
        return await window.ethereum.request({method: "eth_chainId"});
    }

    async function readWallet() {
        if (!window.ethereum) return;
        const accounts = await window.ethereum.request({method: "eth_accounts"});
        const chainId = await window.ethereum.request({method: "eth_chainId"});
        if (!mounted) return;
        const connected = Boolean(accounts && accounts.length > 0);
        const address = connected ? accounts[0] : "";
        setStateValue("wallet", {address, chainId, connected});
        status.textContent = connected
            ? "Wallet terhubung: " + address + " | Chain ID: " + chainId
            : "Wallet belum terhubung.";
    }

    async function connectWallet() {
        if (!window.ethereum) {
            status.textContent =
                "MetaMask tidak ditemukan. Buka aplikasi di browser dengan ekstensi MetaMask.";
            return;
        }
        try {
            status.textContent = "Memeriksa jaringan MetaMask...";
            await ensureNetwork();
            await window.ethereum.request({method: "eth_requestAccounts"});
            await readWallet();
        } catch (error) {
            status.textContent = "Koneksi gagal: " + (error.message || error);
        }
    }

    function onAccountsChanged() { readWallet().catch(() => {}); }
    function onChainChanged() { readWallet().catch(() => {}); }

    button.addEventListener("click", connectWallet);
    if (window.ethereum) {
        window.ethereum.on("accountsChanged", onAccountsChanged);
        window.ethereum.on("chainChanged", onChainChanged);
        readWallet().catch(() => {});
    }

    return () => {
        mounted = false;
        button.removeEventListener("click", connectWallet);
        if (window.ethereum && window.ethereum.removeListener) {
            window.ethereum.removeListener("accountsChanged", onAccountsChanged);
            window.ethereum.removeListener("chainChanged", onChainChanged);
        }
    };
}
"""

TX_HTML = """
<div>
    <button id="send-tx" type="button">Konfirmasi &amp; Kirim via MetaMask</button>
    <p id="tx-status">Transaksi akan ditandatangani oleh wallet MetaMask Anda.</p>
</div>
"""

TX_CSS = WALLET_CSS

TX_JS = """
export default function(component) {
    const { data, parentElement, setStateValue } = component;
    const config = data || {};
    const button = parentElement.querySelector("#send-tx");
    const status = parentElement.querySelector("#tx-status");
    let mounted = true;

    function targetChainHex() {
        return String(config.chainIdHex || "").toLowerCase();
    }

    async function ensureNetwork() {
        if (!window.ethereum) return "";
        const current = await window.ethereum.request({method: "eth_chainId"});
        const target = targetChainHex();
        if (!target || current.toLowerCase() === target) return current;

        status.textContent = "Meminta MetaMask berpindah ke " +
            (config.chainName || "jaringan tujuan") + "...";
        try {
            await window.ethereum.request({
                method: "wallet_switchEthereumChain",
                params: [{chainId: target}]
            });
        } catch (error) {
            if (error.code === 4902 && config.rpcUrl) {
                await window.ethereum.request({
                    method: "wallet_addEthereumChain",
                    params: [{
                        chainId: target,
                        chainName: config.chainName || "Blockchain",
                        nativeCurrency: config.nativeCurrency || {
                            name: "Ether", symbol: "ETH", decimals: 18
                        },
                        rpcUrls: [config.rpcUrl],
                        blockExplorerUrls: config.explorerUrl
                            ? [config.explorerUrl] : []
                    }]
                });
            } else {
                throw error;
            }
        }
        return await window.ethereum.request({method: "eth_chainId"});
    }

    async function sendTransaction() {
        if (!window.ethereum) {
            status.textContent =
                "MetaMask tidak ditemukan. Buka aplikasi di browser dengan ekstensi MetaMask.";
            return;
        }
        if (!config.to || !config.data) {
            status.textContent = "Data transaksi tidak lengkap.";
            return;
        }

        try {
            button.disabled = true;
            await ensureNetwork();
            const accounts = await window.ethereum.request({
                method: "eth_requestAccounts"
            });
            if (!accounts || accounts.length === 0) {
                throw new Error("Wallet belum terhubung.");
            }
            status.textContent = "Menunggu persetujuan MetaMask...";
            const txHash = await window.ethereum.request({
                method: "eth_sendTransaction",
                params: [{
                    from: accounts[0],
                    to: config.to,
                    data: config.data
                }]
            });
            if (!mounted) return;
            setStateValue("tx", {
                hash: txHash, from: accounts[0], error: ""
            });
            status.textContent = "Transaksi dikirim: " + txHash;
        } catch (error) {
            if (!mounted) return;
            setStateValue("tx", {
                hash: "", from: "", error: String(error.message || error)
            });
            status.textContent = "Transaksi gagal: " + (error.message || error);
            button.disabled = false;
        }
    }

    button.addEventListener("click", sendTransaction);
    return () => {
        mounted = false;
        button.removeEventListener("click", sendTransaction);
    };
}
"""

wallet_component = components.component(
    name="ijazah_metamask_wallet",
    html=WALLET_HTML,
    css=WALLET_CSS,
    js=WALLET_JS,
)

tx_component = components.component(
    name="ijazah_metamask_transaction",
    html=TX_HTML,
    css=TX_CSS,
    js=TX_JS,
)


# =========================================================
# 3. KONEKSI WEB3 DAN SMART CONTRACT
# =========================================================

w3 = Web3(Web3.HTTPProvider(RPC_URL, request_kwargs={"timeout": 20}))

if not w3.is_connected():
    st.error(
        f"Tidak dapat terhubung ke jaringan blockchain pada "
        f"{_mask_rpc_url(RPC_URL)}. Pastikan node/RPC aktif dan konfigurasi "
        "RPC_URL benar."
    )
    st.stop()

if DEPLOYMENT_CHAIN_ID is not None and w3.eth.chain_id != DEPLOYMENT_CHAIN_ID:
    st.error(
        f"Jaringan tidak cocok: RPC terhubung ke chain {w3.eth.chain_id}, "
        f"sedangkan deployment.json tercatat untuk chain {DEPLOYMENT_CHAIN_ID}. "
        "Periksa RPC_URL atau deployment.json."
    )
    st.stop()

if not DEPLOYMENT_PATH.exists():
    st.error("deployment.json tidak ditemukan. Periksa hasil deployment kontrak.")
    st.stop()

if not isinstance(_deployment_file, dict):
    st.error("deployment.json tidak dapat dibaca atau formatnya tidak valid.")
    st.stop()

deployment_data = _deployment_file

try:
    CONTRACT_ADDRESS = Web3.to_checksum_address(
        CONTRACT_ADDRESS_OVERRIDE or deployment_data["address"]
    )
except Exception as error:
    st.error(f"Alamat kontrak tidak valid: {error}")
    st.stop()

# Di Streamlit Community Cloud folder artifacts/ tidak ikut ter-commit.
# Gunakan salinan ABI pada contracts/contract.json sebagai fallback.
ABI_PATH = ARTIFACT_PATH if ARTIFACT_PATH.exists() else ABI_FALLBACK_PATH
if not ABI_PATH.exists():
    st.error(
        "File ABI tidak ditemukan. Diperiksa pada:\n"
        f"- {ARTIFACT_PATH}\n"
        f"- {ABI_FALLBACK_PATH}\n"
        "Jalankan `npx hardhat compile` atau pastikan contracts/contract.json ada."
    )
    st.stop()

try:
    with open(ABI_PATH, "r", encoding="utf-8") as file:
        contract_artifact = json.load(file)
    CONTRACT_ABI = contract_artifact["abi"]
    contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=CONTRACT_ABI)
    ADMIN_ADDRESS = Web3.to_checksum_address(contract.functions.admin().call())
except Exception as error:
    st.error(f"Gagal memuat Smart Contract: {_redact(error)}")
    st.stop()

# Kunci admin bersifat opsional agar halaman verifikasi tetap dapat dipakai
# tanpa akses admin. Penerbitan/pencabutan hanya aktif jika kunci valid.
# Jangan pernah menaruh private key asli di source code atau GitHub.
ADMIN_ACCOUNT = None
SIGNER_ADDRESS = None
SIGNER_AVAILABLE = False
SIGNER_CONFIG_ERROR = False
SIGNER_ERROR = ""

if not ADMIN_PRIVATE_KEY:
    # Kondisi normal saat aplikasi dipublikasikan: tidak ada kunci di server.
    SIGNER_ERROR = (
        "Transaksi tulis ditandatangani wallet admin melalui MetaMask di "
        "browser. Private key tidak disimpan di server."
    )
else:
    try:
        ADMIN_ACCOUNT = w3.eth.account.from_key(ADMIN_PRIVATE_KEY)
        SIGNER_ADDRESS = Web3.to_checksum_address(ADMIN_ACCOUNT.address)
        if SIGNER_ADDRESS != ADMIN_ADDRESS:
            SIGNER_CONFIG_ERROR = True
            SIGNER_ERROR = (
                "Private key yang dikonfigurasi bukan milik admin pada smart "
                "contract. Periksa ADMIN_PRIVATE_KEY/DEPLOYER_PRIVATE_KEY dan "
                "deployment.json."
            )
        else:
            SIGNER_AVAILABLE = True
    except Exception:
        SIGNER_CONFIG_ERROR = True
        SIGNER_ERROR = (
            "ADMIN_PRIVATE_KEY tidak valid. Periksa konfigurasi tanpa "
            "membagikan kuncinya."
        )


# Konfigurasi jaringan yang dikirim ke komponen MetaMask di browser.
# Jangan pernah mengirim RPC berisi API key ke browser; gunakan RPC publik.
def build_wallet_config(chain_id, network_name):
    if int(chain_id) == 11155111:
        public_rpc = "https://ethereum-sepolia-rpc.publicnode.com"
        explorer = "https://sepolia.etherscan.io"
    else:
        public_rpc = "http://127.0.0.1:8545"
        explorer = ""
    return {
        "chainIdHex": hex(int(chain_id)),
        "chainName": network_name or "Blockchain",
        "rpcUrl": public_rpc,
        "explorerUrl": explorer,
        "nativeCurrency": {"name": "Ether", "symbol": "ETH", "decimals": 18},
    }


WALLET_CONFIG = build_wallet_config(
    w3.eth.chain_id,
    deployment_data.get("network", "Blockchain"),
)


def send_admin_transaction(function_call):
    """Bangun, tanda tangani, dan kirim transaksi menggunakan kunci admin lokal."""
    if not SIGNER_AVAILABLE:
        raise RuntimeError(SIGNER_ERROR or "Penandatangan admin belum tersedia.")

    nonce = w3.eth.get_transaction_count(SIGNER_ADDRESS, "pending")
    transaction = function_call.build_transaction({
        "from": SIGNER_ADDRESS,
        "nonce": nonce,
        "chainId": w3.eth.chain_id,
        "gas": function_call.estimate_gas({"from": SIGNER_ADDRESS}),
        "gasPrice": w3.eth.gas_price,
    })
    signed_transaction = w3.eth.account.sign_transaction(
        transaction,
        private_key=ADMIN_PRIVATE_KEY,
    )

    # Kompatibilitas Web3.py versi baru dan versi lama.
    raw_transaction = getattr(
        signed_transaction,
        "raw_transaction",
        getattr(signed_transaction, "rawTransaction", None),
    )
    return w3.eth.send_raw_transaction(raw_transaction)


def queue_metamask_transaction(label, calldata, success_message, nomor=""):
    """Simpan transaksi yang akan ditandatangani MetaMask pada rerun berikutnya."""
    if not (wallet_connected and is_admin):
        st.error(
            "Hubungkan wallet admin pada jaringan yang sesuai sebelum "
            "mengirim transaksi."
        )
        return

    st.session_state.pending_tx = {
        "id": f"{label}-{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
        "label": label,
        "to": CONTRACT_ADDRESS,
        "data": calldata,
        "success": success_message,
        "nomor": nomor,
        "page": page,
    }
    st.rerun()


def render_pending_transaction():
    """Tampilkan tombol kirim MetaMask dan proses receipt setelah ditandatangani."""
    pending = st.session_state.get("pending_tx")
    if not pending:
        return

    st.markdown("### Konfirmasi Transaksi MetaMask")
    st.caption(
        f"{pending['label']} akan ditandatangani oleh wallet admin di browser. "
        "Private key tidak dikirim ke server."
    )
    st.code(
        f"Contract : {pending['to']}\n"
        f"Calldata : {pending['data'][:74]}..."
    )

    result = tx_component(
        key=f"metamask_tx_{pending['id']}",
        data={
            "to": pending["to"],
            "data": pending["data"],
            "chainIdHex": WALLET_CONFIG["chainIdHex"],
            "chainName": WALLET_CONFIG["chainName"],
            "rpcUrl": WALLET_CONFIG["rpcUrl"],
            "explorerUrl": WALLET_CONFIG["explorerUrl"],
            "nativeCurrency": WALLET_CONFIG["nativeCurrency"],
        },
        default={"tx": {"hash": "", "from": "", "error": ""}},
        on_tx_change=lambda: None,
    )
    tx_state = result.tx or {}

    if tx_state.get("error"):
        st.error(f"Transaksi ditolak atau gagal: {_redact(tx_state['error'])}")
        if st.button("Batalkan Transaksi", key=f"cancel_tx_{pending['id']}"):
            st.session_state.pending_tx = None
            st.rerun()
        return

    tx_hash = tx_state.get("hash", "")
    if not tx_hash or tx_hash in st.session_state.processed_tx_hashes:
        return

    st.session_state.processed_tx_hashes.add(tx_hash)
    try:
        st.info("Transaksi dikirim. Menunggu konfirmasi blockchain...")
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=180)
        add_transaction_record(
            pending["label"],
            Web3.to_bytes(hexstr=tx_hash),
            receipt,
        )
        message = pending["success"]
        if receipt.status == 1 and pending.get("nomor"):
            try:
                token_id = contract.functions.getTokenId(
                    pending["nomor"]
                ).call()
                message += f" Token ID NFT: {token_id}."
            except Exception:
                pass
        st.session_state.last_tx_result = {
            "status": receipt.status,
            "hash": tx_hash,
            "block": receipt.blockNumber,
            "message": message,
            "page": pending.get("page"),
        }
    except Exception as error:
        st.session_state.last_tx_result = {
            "status": 0,
            "hash": tx_hash,
            "block": None,
            "message": _clean_error(
                error, "Gagal menunggu konfirmasi transaksi."
            ),
            "page": pending.get("page"),
        }

    st.session_state.pending_tx = None
    st.rerun()


def show_last_tx_result():
    result = st.session_state.get("last_tx_result")
    # Notifikasi hanya ditampilkan pada halaman tempat transaksi dibuat.
    if not result or result.get("page") != page:
        return
    if result["status"] == 1:
        st.success(result["message"])
        st.write("Transaction Hash:")
        st.code(result["hash"])
        if result["block"] is not None:
            st.write(f"Block Number: **{result['block']}**")
        st.caption(
            "Transaksi ditandatangani oleh wallet MetaMask dan telah "
            "dikonfirmasi oleh jaringan blockchain."
        )
    else:
        st.error(_redact(result["message"]))
        st.code(result["hash"])
    if st.button("Tutup Notifikasi", key="close_last_tx_result"):
        st.session_state.last_tx_result = None
        st.rerun()


def write_access_mode():
    """Tentukan jalur transaksi tulis: MetaMask, kunci server, atau tidak ada."""
    if is_admin:
        return "metamask"
    if SIGNER_AVAILABLE and not wallet_connected:
        return "server"
    return None


if "riwayat_verifikasi" not in st.session_state:
    st.session_state.riwayat_verifikasi = []
if "transaksi_sesi" not in st.session_state:
    st.session_state.transaksi_sesi = []
if "hash_pdf_sesi" not in st.session_state:
    st.session_state.hash_pdf_sesi = {}
if "pending_tx" not in st.session_state:
    st.session_state.pending_tx = None
if "processed_tx_hashes" not in st.session_state:
    st.session_state.processed_tx_hashes = set()
if "last_tx_result" not in st.session_state:
    st.session_state.last_tx_result = None


# =========================================================
# 4. HELPER FUNCTION
# =========================================================

def get_status(nomor):
    return contract.functions.statusIjazah(nomor).call()


def get_ijazah(nomor):
    return contract.functions.lihatDataIjazah(nomor).call()


def render_verification_result(nomor):
    """Tampilkan hasil verifikasi ijazah dan catat ke riwayat sesi."""
    nomor_diperiksa = nomor.strip()
    try:
        valid = contract.functions.cekKeaslianData(nomor_diperiksa).call()
        terdaftar, dicabut, status_valid = get_status(nomor_diperiksa)

        if not terdaftar:
            hasil = "Tidak ditemukan"
            st.error("IJAZAH TIDAK DITEMUKAN")
        elif dicabut:
            hasil = "Sudah dicabut"
            st.error("IJAZAH SUDAH DICABUT")
        elif valid and status_valid:
            hasil = "Valid"
            st.success("IJAZAH VALID DAN TERCATAT DI BLOCKCHAIN")
        else:
            hasil = "Tidak valid"
            st.warning("IJAZAH TIDAK VALID")

        st.session_state.riwayat_verifikasi.insert(0, {
            "Waktu": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
            "Nomor Ijazah": nomor_diperiksa,
            "Hasil": hasil,
            "Block": w3.eth.block_number,
        })
    except Exception as error:
        st.error("Verifikasi gagal.")
        st.caption(_clean_error(error))


def _contract_for_rpc(rpc_url):
    """Kontrak dengan ABI yang sama, terhubung ke RPC tertentu."""
    if rpc_url == RPC_URL:
        return contract
    provider = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 15}))
    return provider.eth.contract(address=CONTRACT_ADDRESS, abi=CONTRACT_ABI)


def _error_text(error):
    """Gabungkan pesan error dengan body respons RPC bila ada."""
    parts = [str(error)]
    response = getattr(error, "response", None)
    if response is not None:
        try:
            parts.append(str(response.text))
        except Exception:
            pass
    return " ".join(part for part in parts if part)


def _clean_error(error, fallback="Terjadi kesalahan saat membaca data."):
    """Ringkas error blockchain agar tidak menampilkan hex mentah di layar."""
    text = " ".join(_redact(_error_text(error)).split())
    if "execution reverted" in text:
        reason = text.split("execution reverted", 1)[1].lstrip(":").strip()
        for quote_char in ("'", '"'):
            reason = reason.split(quote_char, 1)[0]
        reason = reason.strip(" ,.")
        if reason:
            return f"{fallback} Alasan dari blockchain: {reason}."
    if len(text) > 160:
        text = text[:157] + "..."
    return f"{fallback} Detail: {text}" if text else fallback


def _log_providers():
    """Urutan RPC untuk pencarian event: LOG_RPC_URL, RPC utama, cadangan."""
    urls = []
    for url in (LOG_RPC_URL, RPC_URL):
        if url and url not in urls:
            urls.append(url)
    if DEPLOYMENT_CHAIN_ID == 11155111:
        for url in PUBLIC_SEPOLIA_LOG_RPCS:
            if url not in urls:
                urls.append(url)
    return urls


def _range_limit(error):
    """Ambil batas rentang blok yang disebutkan penyedia RPC, bila ada."""
    text = _error_text(error).lower()
    for pattern in (r"(\d+)\s*blocks?\b", r"blocks?\s*(?:is|of|:)?\s*(\d+)"):
        match = re.search(pattern, text)
        if match:
            return int(match.group(1))
    return None


def _scan_logs_in_chunks(event_name, rpc_url, from_block, chunk_size):
    """Pindai log per potongan blok untuk penyedia dengan batas rentang."""
    provider = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 20}))
    contract_rpc = provider.eth.contract(
        address=CONTRACT_ADDRESS, abi=CONTRACT_ABI
    )
    events = contract_rpc.events
    latest_block = provider.eth.block_number
    logs = []
    start = from_block
    while start <= latest_block:
        end = min(start + chunk_size - 1, latest_block)
        logs.extend(
            getattr(events, event_name).get_logs(
                from_block=start,
                to_block=end,
            )
        )
        start = end + 1
    return logs


def get_event_logs(event_name, from_block):
    """Baca log event, dengan cadangan RPC bila penyedia membatasi rentang.

    Mengembalikan (logs, error, nama_rpc). ``error`` sudah dibersihkan dari
    URL/API key agar aman ditampilkan pada halaman publik.
    """
    last_error = ""

    for rpc_url in _log_providers():
        try:
            events = _contract_for_rpc(rpc_url).events
            logs = getattr(events, event_name).get_logs(
                from_block=from_block,
                to_block="latest",
            )
            return logs, None, rpc_url
        except Exception as error:
            last_error = _redact(_error_text(error))[:300]
            # Penyedia dengan batas rentang besar (misalnya 1000 blok) masih
            # bisa dipakai lewat pemindaian bertahap. Batas kecil seperti 10
            # blok menghasilkan terlalu banyak permintaan untuk sejarah panjang.
            limit = _range_limit(error)
            if limit and limit >= 500:
                try:
                    logs = _scan_logs_in_chunks(
                        event_name, rpc_url, from_block, limit
                    )
                    return logs, None, rpc_url
                except Exception as chunk_error:
                    last_error = _redact(_error_text(chunk_error))[:300]
            continue

    return [], last_error, None


def get_issued_certificates():
    """Membaca event penerbitan dari node blockchain untuk membangun daftar."""
    logs, event_error, log_rpc = get_event_logs(
        "IjazahDitambahkan", EVENT_FROM_BLOCK
    )
    if event_error:
        return [], event_error, None

    certificates = []
    seen = set()
    for log in logs:
        args = log["args"]
        nomor = args["nomorIjazah"]
        if nomor in seen:
            continue
        seen.add(nomor)
        try:
            data = get_ijazah(nomor)
            terdaftar, dicabut, valid = get_status(nomor)
            certificates.append({
                "Token ID": int(args["tokenId"]),
                "Nomor Ijazah": data[3],
                "Nama": data[0],
                "NIM": data[1],
                "Program Studi": data[2],
                "Tahun Lulus": int(data[4]),
                "Status": (
                    "Dicabut" if dicabut else
                    "Valid" if valid else
                    "Tidak Valid"
                ),
            })
        except Exception:
            continue

    certificates.sort(key=lambda item: item["Token ID"])
    return certificates, None, log_rpc


def add_transaction_record(label, tx_hash, receipt):
    st.session_state.transaksi_sesi.insert(0, {
        "Waktu": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
        "Aktivitas": label,
        "Transaction Hash": tx_hash.hex(),
        "Block": receipt.blockNumber,
        "Status": "Berhasil" if receipt.status == 1 else "Gagal",
    })


def show_tx_result(tx_hash, receipt, success_message):
    if receipt.status == 1:
        st.success(success_message)
        st.write("Transaction Hash:")
        st.code(tx_hash.hex())
        st.write(f"Block Number: **{receipt.blockNumber}**")
        st.caption("Transaksi telah dikonfirmasi oleh jaringan blockchain.")
    else:
        st.error("Transaksi gagal diproses oleh blockchain.")


def build_diploma_pdf(data, token_id, owner):
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "JudulIjazah",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=18,
        leading=23,
        spaceAfter=12,
        textColor=colors.HexColor("#183B5B"),
    )
    subtitle_style = ParagraphStyle(
        "SubjudulIjazah",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=10,
        leading=15,
    )
    elements = [
        Paragraph("DOKUMEN DATA IJAZAH AKADEMIK", title_style),
        Paragraph(
            "Dokumen informasi yang diambil dari Sistem Verifikasi "
            "Ijazah berbasis blockchain",
            subtitle_style,
        ),
        Spacer(1, 1 * cm),
    ]
    rows = [
        ["Keterangan", "Data"],
        ["Nama Lengkap", str(data[0])],
        ["NIM", str(data[1])],
        ["Program Studi", str(data[2])],
        ["Nomor Ijazah", str(data[3])],
        ["Tahun Lulus", str(data[4])],
        ["Token ID NFT", str(token_id)],
        ["Pemilik NFT", str(owner)],
        ["Alamat Penerbit/Admin", str(ADMIN_ADDRESS)],
        ["Alamat Smart Contract", str(CONTRACT_ADDRESS)],
        ["Waktu Dokumen Dibuat", datetime.now().strftime("%d-%m-%Y %H:%M:%S")],
    ]
    table_data = [
        [Paragraph(escape(str(cell)), styles["BodyText"]) for cell in row]
        for row in rows
    ]
    table = Table(table_data, colWidths=[5 * cm, 11 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 1), (0, -1), colors.HexColor("#EAF0F6")),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 0.7 * cm))
    elements.append(Paragraph(
        "Catatan: Dokumen ini merupakan keluaran aplikasi untuk menampilkan "
        "data ijazah yang tercatat pada smart contract. Dokumen ini bukan "
        "pengganti ijazah resmi yang diterbitkan oleh perguruan tinggi.",
        styles["Italic"],
    ))
    document.build(elements)
    buffer.seek(0)
    return buffer.getvalue()


# =========================================================
# 5. STATUS WALLET DAN SIDEBAR
# =========================================================

wallet_result = wallet_component(
    key="ijazah_metamask",
    data=WALLET_CONFIG,
    default={
        "wallet": {
            "address": "",
            "chainId": "",
            "connected": False,
        }
    },
    on_wallet_change=lambda: None,
)

wallet = wallet_result.wallet
wallet_connected = bool(
    wallet
    and wallet.get("connected")
    and wallet.get("address")
)

wallet_address = ""
wallet_chain_id = None
network_ok = False
is_admin = False

if wallet_connected:
    try:
        wallet_address = Web3.to_checksum_address(wallet["address"])
        wallet_chain_id = int(str(wallet.get("chainId", "")), 16)
        network_ok = wallet_chain_id == int(w3.eth.chain_id)
        is_admin = network_ok and wallet_address == ADMIN_ADDRESS
    except (ValueError, TypeError):
        wallet_connected = False

with st.sidebar:
    st.markdown(
        """
        <div style="
            padding: 10px 8px 18px 8px;
            display:flex;
            align-items:center;
            gap:12px;
        ">
          <div style="
              width:42px;height:42px;border-radius:13px;
              background:linear-gradient(145deg,#20C7E8,#087FA8);
              display:flex;align-items:center;justify-content:center;
              color:#061629;font-size:23px;font-weight:900;
              box-shadow:0 5px 18px rgba(32,199,232,.18);
          ">🎓</div>
          <div>
            <div style="font-size:16px;font-weight:800;letter-spacing:.5px;color:#EAF4FF;">
              IJAZAH CHAIN
            </div>
            <div style="font-size:10px;letter-spacing:1.3px;color:#8FAAC4;">
              ACADEMIC PLATFORM
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div style="display:flex;align-items:center;gap:10px;
                    padding:6px 10px 10px 10px;">
          <span style="font-size:10px;font-weight:800;letter-spacing:1.8px;
                       color:#6F8DAA;">MENU UTAMA</span>
          <span style="flex:1;height:1px;
                       background:linear-gradient(90deg,#1C3855,transparent);"></span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    nav_items = [
        "Dashboard",
        "Certificate List",
        "Issue Certificate",
        "Certificate Detail",
        "Verify Certificate",
        "Wallet & Transaction",
        "Cabut Ijazah",
        "Informasi NFT",
        "Cetak Ijazah",
        "Riwayat Verifikasi",
    ]
    nav_icons = {
        "Dashboard": "⌂",
        "Certificate List": "▤",
        "Issue Certificate": "＋",
        "Certificate Detail": "▣",
        "Verify Certificate": "✓",
        "Wallet & Transaction": "◈",
        "Cabut Ijazah": "⊘",
        "Informasi NFT": "◇",
        "Cetak Ijazah": "▧",
        "Riwayat Verifikasi": "◷",
    }

    if "nav_page" not in st.session_state:
        st.session_state.nav_page = (
            "Verify Certificate" if QR_VERIFY_NUMBER else nav_items[0]
        )

    page = st.radio(
        "Navigasi",
        nav_items,
        format_func=lambda item: f"{nav_icons.get(item, '•')}  {item}",
        label_visibility="collapsed",
        key="nav_page",
    )

    st.markdown(
        """
        <div style="
            margin:18px 0 10px 0;padding:13px 13px 12px 13px;
            border:1px solid #1F405D;border-radius:12px;
            background:linear-gradient(145deg,#102640,#0B1B30);
        ">
          <div style="font-size:10px;font-weight:800;letter-spacing:1.5px;color:#6F8DAA;">
            NETWORK STATUS
          </div>
          <div style="margin-top:9px;color:#76EAC3;font-size:12px;font-weight:700;">
            ● &nbsp; BLOCKCHAIN CONNECTED
          </div>
          <div style="margin-top:9px;font-size:11px;color:#A7BCD0;line-height:1.8;">
            Chain ID &nbsp; <b style="color:#EAF4FF;">{chain_id}</b><br>
            Latest Block &nbsp; <b style="color:#EAF4FF;">{block_number}</b><br>
            Network &nbsp; <b style="color:#EAF4FF;">{network}</b><br>
            Config &nbsp; <b style="color:#EAF4FF;">{config_source}</b>
          </div>
        </div>
        """.format(
            chain_id=w3.eth.chain_id,
            block_number=w3.eth.block_number,
            network=deployment_data.get("network", "Blockchain"),
            config_source=RPC_SOURCE_LABEL,
        ),
        unsafe_allow_html=True,
    )

    if SIGNER_CONFIG_ERROR:
        st.warning(SIGNER_ERROR)
    elif not SIGNER_AVAILABLE and not wallet_connected:
        st.caption(SIGNER_ERROR)


# =========================================================
# 6. DASHBOARD
# =========================================================

if page == "Dashboard":
    hero(
        "Dashboard",
        "Pusat informasi penerbitan dan verifikasi ijazah akademik.",
    )

    certificates, event_error, _log_rpc = get_issued_certificates()
    total_ijazah = len(certificates)
    total_valid = sum(1 for item in certificates if item["Status"] == "Valid")
    total_dicabut = sum(1 for item in certificates if item["Status"] == "Dicabut")
    total_verifikasi = len(st.session_state.riwayat_verifikasi)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Ijazah", total_ijazah)
    c2.metric("Ijazah Valid", total_valid)
    c3.metric("Ijazah Dicabut", total_dicabut)
    c4.metric("Total Verifikasi Sesi", total_verifikasi)

    st.markdown("### Ringkasan Blockchain")
    left, right = st.columns(2)
    with left:
        info_card("Status Koneksi", "Terhubung" if w3.is_connected() else "Terputus")
        st.write("")
        info_card("Chain ID", str(w3.eth.chain_id))
    with right:
        info_card("Block Terbaru", str(w3.eth.block_number))
        st.write("")
        info_card("Smart Contract", CONTRACT_ADDRESS[:12] + "..." + CONTRACT_ADDRESS[-8:])

    st.markdown("### Aktivitas Verifikasi Terbaru")
    if st.session_state.riwayat_verifikasi:
        st.dataframe(
            st.session_state.riwayat_verifikasi[:5],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Belum ada verifikasi pada sesi aplikasi ini.")

    if event_error:
        st.warning(
            "Daftar ijazah belum dapat dibaca dari event kontrak. "
            f"Detail: {event_error}"
        )


# =========================================================
# 7. CERTIFICATE LIST
# =========================================================

elif page == "Certificate List":
    hero(
        "Certificate List",
        "Daftar ijazah yang diterbitkan dan tercatat pada blockchain.",
    )
    certificates, event_error, _log_rpc = get_issued_certificates()

    if event_error:
        st.error(f"Gagal membaca event penerbitan: {_redact(event_error)}")
        st.caption(
            "Pastikan RPC mengarah ke jaringan tempat kontrak ini di-deploy "
            "dan ABI sesuai dengan kontrak."
        )
    elif certificates:
        search = st.text_input(
            "Cari berdasarkan nama, NIM, atau nomor ijazah",
            key="search_certificate_list",
        )
        filtered = [
            item for item in certificates
            if search.lower() in (
                item["Nama"] + " " + item["NIM"] + " " + item["Nomor Ijazah"]
            ).lower()
        ] if search else certificates

        st.caption(f"Menampilkan {len(filtered)} dari {len(certificates)} ijazah.")
        st.dataframe(filtered, use_container_width=True, hide_index=True)
    else:
        st.info("Belum ada ijazah yang diterbitkan pada blockchain.")


# =========================================================
# 8. ISSUE CERTIFICATE
# =========================================================

elif page == "Issue Certificate":
    hero(
        "Issue Certificate",
        "Terbitkan ijazah baru dan mint NFT kepada wallet pemilik.",
    )
    show_last_tx_result()

    access_mode = write_access_mode()
    if access_mode is None:
        st.warning(
            "Fitur penerbitan hanya tersedia jika MetaMask terhubung "
            "menggunakan wallet admin pada jaringan yang sesuai dengan "
            "deployment.json."
        )
    elif access_mode == "metamask":
        st.info(
            "Transaksi akan ditandatangani oleh wallet admin melalui MetaMask. "
            "Private key tidak disimpan di server."
        )

    # Uploader diletakkan di luar form agar hash PDF bisa dipreview sebelum
    # tombol "Terbitkan Ijazah" ditekan.
    uploaded_pdf = st.file_uploader(
        "Unggah PDF ijazah (opsional, untuk menghitung SHA-256)",
        type=["pdf"],
        key="upload_issue_pdf",
    )

    with st.form("form_tambah_ijazah"):
        col1, col2 = st.columns(2)
        with col1:
            nama = st.text_input("Nama Lengkap")
            nim = st.text_input("NIM")
            prodi = st.text_input("Program Studi")
        with col2:
            nomor = st.text_input("Nomor Ijazah")
            tahun = st.number_input(
                "Tahun Lulus",
                min_value=1,
                max_value=2100,
                value=2026,
                step=1,
            )
            pemilik = st.text_input("Alamat Wallet Pemilik NFT")

        submit_tambah = st.form_submit_button(
            "Terbitkan Ijazah",
            type="primary",
            use_container_width=True,
        )

    if uploaded_pdf is not None:
        pdf_bytes = uploaded_pdf.getvalue()
        pdf_hash = hashlib.sha256(pdf_bytes).hexdigest()
        st.success("File PDF berhasil dibaca dan hash SHA-256 berhasil dihitung.")
        st.code(pdf_hash)
        st.caption(
            "Penting: kontrak Solidity saat ini belum memiliki field untuk "
            "menyimpan hash. Hash ini hanya ditampilkan di aplikasi dan belum "
            "disimpan permanen di blockchain."
        )
        st.session_state.hash_pdf_sesi[nomor.strip() or "belum_diisi"] = pdf_hash

    if submit_tambah:
        if access_mode is None:
            st.error("Hanya wallet admin yang dapat menerbitkan ijazah.")
        elif not all([nama.strip(), nim.strip(), prodi.strip(), nomor.strip(), pemilik.strip()]):
            st.error("Semua data wajib diisi.")
        elif not Web3.is_address(pemilik):
            st.error("Alamat wallet pemilik tidak valid.")
        elif int(tahun) < 1:
            st.error("Tahun lulus tidak valid.")
        else:
            pemilik_checksum = Web3.to_checksum_address(pemilik.strip())
            if access_mode == "metamask":
                calldata = contract.encode_abi(
                    "tambahIjazah",
                    args=[
                        nama.strip(),
                        nim.strip(),
                        prodi.strip(),
                        nomor.strip(),
                        int(tahun),
                        pemilik_checksum,
                    ],
                )
                queue_metamask_transaction(
                    "Penerbitan Ijazah",
                    calldata,
                    "Ijazah berhasil diterbitkan!",
                    nomor.strip(),
                )
            else:
                try:
                    tx_hash = send_admin_transaction(
                        contract.functions.tambahIjazah(
                            nama.strip(),
                            nim.strip(),
                            prodi.strip(),
                            nomor.strip(),
                            int(tahun),
                            pemilik_checksum,
                        )
                    )
                    st.info("Transaksi dikirim. Menunggu konfirmasi blockchain...")
                    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
                    add_transaction_record("Penerbitan Ijazah", tx_hash, receipt)
                    if receipt.status == 1:
                        token_id = contract.functions.getTokenId(nomor.strip()).call()
                        show_tx_result(tx_hash, receipt, "Ijazah berhasil diterbitkan!")
                        st.metric("Token ID NFT", token_id)
                    else:
                        st.error("Transaksi penerbitan gagal.")
                except Exception as error:
                    st.error("Gagal menerbitkan ijazah.")
                    st.caption(_clean_error(error))

    render_pending_transaction()


# =========================================================
# 9. CERTIFICATE DETAIL
# =========================================================

elif page == "Certificate Detail":
    hero(
        "Certificate Detail",
        "Lihat detail data, status keabsahan, dan informasi NFT ijazah.",
    )
    nomor_detail = st.text_input("Masukkan Nomor Ijazah", key="nomor_detail")

    if st.button("Tampilkan Detail", type="primary"):
        if not nomor_detail.strip():
            st.warning("Nomor ijazah wajib diisi.")
        else:
            try:
                nomor_bersih = nomor_detail.strip()
                data = get_ijazah(nomor_bersih)
                terdaftar, dicabut, valid = get_status(nomor_bersih)
                token_id = contract.functions.getTokenId(nomor_bersih).call()
                owner = contract.functions.getOwner(token_id).call()

                st.markdown("### Informasi Ijazah")
                a, b = st.columns(2)
                with a:
                    st.write("**Nama Lengkap**")
                    st.write(data[0])
                    st.write("**NIM**")
                    st.write(data[1])
                    st.write("**Program Studi**")
                    st.write(data[2])
                with b:
                    st.write("**Nomor Ijazah**")
                    st.write(data[3])
                    st.write("**Tahun Lulus**")
                    st.write(data[4])
                    st.write("**Token ID NFT**")
                    st.write(token_id)

                st.markdown("### Informasi Blockchain")
                st.write("**Alamat Penerbit/Admin:**")
                st.code(ADMIN_ADDRESS)
                st.write("**Pemilik NFT:**")
                st.code(owner)
                st.write("**Alamat Smart Contract:**")
                st.code(CONTRACT_ADDRESS)

                if not terdaftar:
                    st.error("Ijazah tidak ditemukan.")
                elif dicabut:
                    st.error("Status: SUDAH DICABUT")
                elif valid:
                    st.success("Status: AKTIF / VALID")
                else:
                    st.warning("Status: TIDAK VALID")

                if nomor_bersih in st.session_state.hash_pdf_sesi:
                    st.caption("Hash PDF pada sesi aplikasi:")
                    st.code(st.session_state.hash_pdf_sesi[nomor_bersih])
            except Exception as error:
                st.error("Data ijazah tidak ditemukan atau gagal dibaca.")
                st.caption(_clean_error(error))


# =========================================================
# 10. VERIFY CERTIFICATE
# =========================================================

elif page == "Verify Certificate":
    hero(
        "Verify Certificate",
        "Periksa keaslian ijazah berdasarkan nomor ijazah yang tercatat di blockchain.",
    )

    query_verify = _query_param("verify")
    nomor_cek = st.text_input(
        "Nomor Ijazah",
        value=query_verify,
        key="nomor_verifikasi",
        placeholder="Contoh: IJZ-001",
    )

    if st.button("Verifikasi Ijazah", type="primary", use_container_width=True):
        if not nomor_cek.strip():
            st.warning("Nomor ijazah wajib diisi.")
        else:
            render_verification_result(nomor_cek)
    elif query_verify and st.session_state.get("qr_verified") != query_verify:
        # Tautan QR langsung menampilkan hasil tanpa perlu klik tombol.
        st.session_state.qr_verified = query_verify
        render_verification_result(query_verify)

    st.divider()
    st.markdown("### Verifikasi menggunakan QR Code")
    st.caption(
        "QR Code dapat dibuat dari halaman Certificate Detail atau Issue Certificate "
        "setelah nomor ijazah tersedia."
    )
    nomor_qr = st.text_input("Nomor ijazah untuk membuat QR Code", key="nomor_qr")
    if st.button("Buat QR Code"):
        if not nomor_qr.strip():
            st.warning("Masukkan nomor ijazah terlebih dahulu.")
        elif not QR_AVAILABLE:
            st.warning("Library QR Code belum terpasang. Jalankan: pip install qrcode[pil]")
        else:
            try:
                # URL ini akan membuka aplikasi dengan nomor terisi pada halaman verifikasi.
                verify_url = (
                    APP_BASE_URL + "/?verify=" + quote(nomor_qr.strip())
                )
                qr_image = qrcode.make(verify_url)

                qr_buffer = BytesIO()
                qr_image.save(qr_buffer, format="PNG")
                qr_buffer.seek(0)

                st.image(
                    qr_buffer.getvalue(),
                    caption="Pindai QR Code untuk membuka halaman verifikasi",
                    width=250
                )
                st.code(verify_url)
                st.caption(
                    "URL mengikuti APP_BASE_URL. Untuk akses publik, atur "
                    "APP_BASE_URL ke domain aplikasi yang sudah dipublikasikan."
                )
            except Exception as error:
                st.error(f"Gagal membuat QR Code: {error}")


# =========================================================
# 11. WALLET & TRANSACTION
# =========================================================

elif page == "Wallet & Transaction":
    hero(
        "Wallet & Transaction",
        "Informasi koneksi MetaMask, jaringan, admin, dan transaksi aplikasi.",
    )

    st.markdown("### Hubungkan Wallet")
    wallet_result = wallet_component(
        key="ijazah_metamask_wallet_page",
        data=WALLET_CONFIG,
        default={
            "wallet": {"address": "", "chainId": "", "connected": False}
        },
        on_wallet_change=lambda: None,
    )
    wallet_page = wallet_result.wallet
    connected_page = bool(
        wallet_page
        and wallet_page.get("connected")
        and wallet_page.get("address")
    )

    if connected_page:
        try:
            address_page = Web3.to_checksum_address(wallet_page["address"])
            chain_page = int(str(wallet_page.get("chainId", "")), 16)
            st.success("Wallet MetaMask terhubung.")
            st.code(address_page)
            st.write(f"Chain ID MetaMask: **{chain_page}**")
            st.write(f"Chain ID Aplikasi: **{w3.eth.chain_id}**")
            if chain_page != w3.eth.chain_id:
                st.error("Jaringan MetaMask dan jaringan aplikasi belum sesuai.")
            elif address_page == ADMIN_ADDRESS:
                st.success("Wallet terhubung sebagai ADMIN.")
            else:
                st.warning("Wallet terhubung, tetapi bukan wallet admin.")
        except Exception as error:
            st.error(f"Gagal membaca informasi wallet: {error}")
    else:
        st.info("Wallet belum terhubung.")

    st.divider()
    st.markdown("### Informasi Jaringan")
    c1, c2, c3 = st.columns(3)
    c1.metric("Chain ID", w3.eth.chain_id)
    c2.metric("Block Terbaru", w3.eth.block_number)
    c3.metric("Status", "Connected")
    st.write("**Alamat Smart Contract**")
    st.code(CONTRACT_ADDRESS)
    st.write("**Alamat Admin Smart Contract**")
    st.code(ADMIN_ADDRESS)

    try:
        balance = w3.eth.get_balance(ADMIN_ADDRESS)
        st.metric("Saldo Admin", f"{float(w3.from_wei(balance, 'ether')):.6f} ETH")
    except Exception:
        st.info("Saldo admin tidak dapat dibaca.")

    st.divider()
    st.markdown("### Transaksi pada Sesi Aplikasi")
    if st.session_state.transaksi_sesi:
        st.dataframe(
            st.session_state.transaksi_sesi,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Belum ada transaksi yang dilakukan melalui sesi aplikasi ini.")

    st.warning(
        "Catatan keamanan: transaksi tulis ditandatangani oleh wallet admin "
        "melalui MetaMask di browser. ADMIN_PRIVATE_KEY di server hanya dipakai "
        "sebagai fallback untuk pengembangan lokal dan tidak diperlukan di "
        "Streamlit Community Cloud. Jangan pernah membagikan private key."
    )


# =========================================================
# 12. CABUT IJAZAH
# =========================================================

elif page == "Cabut Ijazah":
    hero(
        "Pencabutan Ijazah",
        "Ubah status keabsahan ijazah melalui transaksi Smart Contract.",
    )
    show_last_tx_result()

    access_mode = write_access_mode()
    if access_mode is None:
        st.warning("Pencabutan hanya dapat dilakukan oleh wallet admin.")
    elif access_mode == "metamask":
        st.info(
            "Transaksi pencabutan akan ditandatangani oleh wallet admin "
            "melalui MetaMask."
        )

    with st.form("form_cabut_ijazah"):
        nomor_cabut = st.text_input("Nomor Ijazah")
        alasan = st.text_area("Alasan Pencabutan")
        submit_cabut = st.form_submit_button(
            "Cabut Ijazah",
            type="primary",
            use_container_width=True,
        )

    if submit_cabut:
        if access_mode is None:
            st.error("Hanya admin yang dapat mencabut ijazah.")
        elif not nomor_cabut.strip() or not alasan.strip():
            st.warning("Nomor ijazah dan alasan wajib diisi.")
        elif access_mode == "metamask":
            calldata = contract.encode_abi(
                "cabutIjazah",
                args=[nomor_cabut.strip(), alasan.strip()],
            )
            queue_metamask_transaction(
                "Pencabutan Ijazah",
                calldata,
                "Ijazah berhasil dicabut.",
                nomor_cabut.strip(),
            )
        else:
            try:
                tx_hash = send_admin_transaction(
                    contract.functions.cabutIjazah(
                        nomor_cabut.strip(),
                        alasan.strip(),
                    )
                )
                st.info("Transaksi dikirim. Menunggu konfirmasi...")
                receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
                add_transaction_record("Pencabutan Ijazah", tx_hash, receipt)
                show_tx_result(tx_hash, receipt, "Ijazah berhasil dicabut.")
            except Exception as error:
                st.error("Gagal mencabut ijazah.")
                st.caption(_clean_error(error))

    render_pending_transaction()


# =========================================================
# 13. INFORMASI NFT
# =========================================================

elif page == "Informasi NFT":
    hero(
        "Informasi NFT",
        "Periksa Token ID dan wallet pemilik NFT ijazah.",
    )
    nomor_nft = st.text_input("Masukkan Nomor Ijazah", key="nomor_nft")
    if st.button("Cek Informasi NFT", type="primary"):
        if not nomor_nft.strip():
            st.warning("Nomor ijazah wajib diisi.")
        else:
            try:
                token_id = contract.functions.getTokenId(nomor_nft.strip()).call()
                owner = contract.functions.getOwner(token_id).call()
                st.metric("Token ID", token_id)
                st.write("**Pemilik NFT:**")
                st.code(owner)
                st.write("**Alamat Smart Contract:**")
                st.code(CONTRACT_ADDRESS)
            except Exception as error:
                st.error("NFT tidak ditemukan.")
                st.caption(_clean_error(error))


# =========================================================
# 14. CETAK IJAZAH
# =========================================================

elif page == "Cetak Ijazah":
    hero(
        "Cetak Ijazah",
        "Buat dokumen PDF berdasarkan data ijazah yang tersimpan di Smart Contract.",
    )
    nomor_cetak = st.text_input("Masukkan Nomor Ijazah", key="nomor_cetak")

    if st.button("Buat Dokumen Ijazah", type="primary"):
        if not nomor_cetak.strip():
            st.warning("Nomor ijazah wajib diisi.")
        else:
            try:
                nomor_bersih = nomor_cetak.strip()
                terdaftar, dicabut, valid = get_status(nomor_bersih)
                if not terdaftar:
                    st.error("Ijazah tidak ditemukan di blockchain.")
                elif dicabut or not valid:
                    st.error("Ijazah sudah dicabut atau tidak valid sehingga tidak dapat dicetak.")
                else:
                    # Fungsi cetakIjazah pada kontrak memvalidasi status ijazah.
                    contract.functions.cetakIjazah(nomor_bersih).call()
                    data = get_ijazah(nomor_bersih)
                    token_id = contract.functions.getTokenId(nomor_bersih).call()
                    owner = contract.functions.getOwner(token_id).call()
                    pdf_bytes = build_diploma_pdf(data, token_id, owner)
                    st.success("Dokumen ijazah berhasil dibuat.")
                    st.download_button(
                        label="Unduh Ijazah (PDF)",
                        data=pdf_bytes,
                        file_name=f"Ijazah_{nomor_bersih}.pdf",
                        mime="application/pdf",
                    )
            except Exception as error:
                st.error("Gagal membuat dokumen ijazah.")
                st.caption(_clean_error(error))


# =========================================================
# 15. RIWAYAT VERIFIKASI
# =========================================================

elif page == "Riwayat Verifikasi":
    hero(
        "Riwayat Verifikasi",
        "Catatan pemeriksaan ijazah selama sesi aplikasi Streamlit berlangsung.",
    )
    history = st.session_state.get("riwayat_verifikasi", [])
    if history:
        st.dataframe(history, use_container_width=True, hide_index=True)
        st.info(
            "Riwayat ini masih disimpan pada session_state Streamlit. "
            "Data dapat hilang saat sesi berakhir atau aplikasi dimulai ulang. "
            "Penyimpanan permanen melalui event blockchain bukan persyaratan "
            "modul praktikum ini."
        )
        if st.button("Hapus Riwayat Sesi"):
            st.session_state.riwayat_verifikasi = []
            st.rerun()
    else:
        st.info("Belum ada riwayat. Lakukan pemeriksaan melalui menu Verify Certificate.")


# =========================================================
# 16. FOOTER
# =========================================================

st.divider()
st.caption(
    "Sistem Verifikasi Ijazah Akademik | Web3.py • Hardhat • ERC-721 • Streamlit"
)
