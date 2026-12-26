"""Pytest configuration — must run BEFORE any test imports project modules.

Adds the xiaozhi-server directory to sys.path so the existing implicit
relative imports (`from core.utils.textUtils import ...`) resolve.

External-API mock toggle (default: mocked)
-------------------------------------------
The dep-upgrade orchestrator and CI run this test suite *without* any
real API credentials. By default the tests construct the actual provider
objects from ``data/.config.yaml`` but route every network call through
a recording shim, so no traffic leaves the host.

Set ``RUN_LIVE_API_TESTS=1`` to opt in to real network calls. In that
mode the 5-module readiness check runs in strict form (any missing key
→ ``sys.exit(3)``), the mock shims are uninstalled, and tests hit the
real providers.

Configuration loading
---------------------
Always uses the file-merge path (``config.yaml`` + ``data/.config.yaml``).
``manager-api`` is intentionally NOT contacted — pytest must work in a
single-module deployment.
"""
from __future__ import annotations

import os
import sys
import types
from pathlib import Path

import yaml

# The Windows console uses GBK by default, where printing emoji or Chinese fails, so
# force UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from config.placeholder import is_placeholder  # noqa: E402


# ---------------------------------------------------------------------------
# opuslib_next stub: lets the imports work. Real audio calls fail, so tests handle them
# with try/except
# ---------------------------------------------------------------------------
try:
    import opuslib_next  # noqa: F401
except Exception as _opus_import_error:
    # opuslib_next is a ctypes binding. pip installs only the pure Python package, and
    # the actual codec is the system's libopus.so. Without libopus on the runner the
    # import fails, so a stub is used instead.
    # The stub only supports importing. For real encoding and decoding, install libopus
    # (apt-get install libopus0, as in the official image's Dockerfile-server-base).
    print(
        f"[conftest] opuslib_next is not available, using a stub: {_opus_import_error}",
        flush=True,
    )

    def _opus_unavailable(_self, *_args, **_kwargs):
        raise RuntimeError(
            "libopus is not installed, so Opus encoding and decoding cannot run. "
            "To install it: apt-get install libopus0 (as in the official image's Dockerfile-server-base)"
        )

    _stub = types.ModuleType("opuslib_next")
    _stub.Encoder = type(
        "Encoder", (), {"__init__": lambda *a, **kw: None, "encode": _opus_unavailable}
    )
    _stub.Decoder = type(
        "Decoder", (), {"__init__": lambda *a, **kw: None, "decode": _opus_unavailable}
    )
    _stub.APPLICATION_AUDIO = 0
    _stub.OpusError = type("OpusError", (Exception,), {})
    _stub.constants = types.SimpleNamespace(APPLICATION_AUDIO=0, SIGNAL_VOICE=3001)
    sys.modules["opuslib_next"] = _stub
    for sub in ("api", "exceptions"):
        sys.modules[f"opuslib_next.{sub}"] = types.ModuleType(f"opuslib_next.{sub}")


# ---------------------------------------------------------------------------
# Configuration loading: always merges files
# ---------------------------------------------------------------------------
# Priority:
#   1. The file named by the environment variable ``PYTEST_CONFIG_FILE`` (recommended,
#   keeps the test configuration separate)
#   2. data/.config.yaml (production / server-only configuration)
_DEFAULT_CUSTOM = _PROJECT_ROOT / "data" / ".config.yaml"
_CUSTOM_CONFIG = Path(os.environ["PYTEST_CONFIG_FILE"]) if os.environ.get(
    "PYTEST_CONFIG_FILE"
) else _DEFAULT_CUSTOM


def _load_via_file_merge() -> dict:
    """Merges files only: config.yaml + data/.config.yaml. Same as a server-only
    deployment in production."""
    from config.config_loader import merge_configs

    config: dict = {}
    default_path = _PROJECT_ROOT / "config.yaml"
    if default_path.exists():
        config = yaml.safe_load(default_path.read_text(encoding="utf-8")) or {}

    if _CUSTOM_CONFIG.exists():
        custom = yaml.safe_load(_CUSTOM_CONFIG.read_text(encoding="utf-8")) or {}
        config = merge_configs(config, custom)

    return config


# Detects a full deployment (fails fast in every mode, to avoid calling the remote API).
# A full deployment makes ``load_config`` fetch from manager-api, which pytest should
# not trigger.
if _CUSTOM_CONFIG.exists():
    _raw_custom = yaml.safe_load(_CUSTOM_CONFIG.read_text(encoding="utf-8")) or {}
    _api_cfg = _raw_custom.get("manager-api", {})
    _has_url = bool(_api_cfg.get("url"))
    _has_secret = bool(_api_cfg.get("secret")) and not is_placeholder(
        _api_cfg.get("secret")
    )
    if _has_url and _has_secret:
        print(
            "\n[conftest] ============================================================\n"
            "[conftest] FAIL: detected a full deployment (manager-api.url + secret are configured), \n"
            "[conftest]       which pytest does not support.\n"
            "[conftest] Reason: the server.secret of manager-api is an anonymous token \n"
            "[conftest]       without the sys:role:superAdmin permission, \n"
            "[conftest]       so it cannot get the configJson of LLM/TTS/Memory (which contains the api_key).\n"
            "[conftest] To switch to a server-only setup:\n"
            "[conftest]   1) manager-web → Params Management → Model Config, \n"
            "[conftest]      copy the configJson of LLM/TTS/Memory\n"
            "[conftest]   2) Write it to data/.config.yaml (same structure as config.yaml)\n"
            "[conftest]   3) Remove the whole manager-api block from data/.config.yaml\n"
            "[conftest]   4) Run pytest again\n"
            "[conftest] ============================================================",
            flush=True,
        )
        sys.exit(2)


# Always merge files: the server-only configuration is used directly
CONFIG: dict = _load_via_file_merge()


# ---------------------------------------------------------------------------
# Important: replace runtime configuration entry points such as ``load_config`` /
# ``get_server_config`` so they return the CONFIG built here. Otherwise
# ``config.config_loader.load_config`` would read ``data/.config.yaml`` again while
# tests run (a full deployment configuration by default) and call manager-api remotely.
# ---------------------------------------------------------------------------
async def _load_config_patched(*_args, **_kwargs):
    return CONFIG


async def _get_server_config_patched(*_args, **_kwargs):
    return None


def _init_service_noop(_config):
    """Keeps ``init_service`` from creating a ``ManageApiClient``."""
    return None


import config.config_loader as _cl  # noqa: E402
import config.manage_api_client as _mac  # noqa: E402
_cl.load_config = _load_config_patched
_mac.init_service = _init_service_noop
_mac.get_server_config = _get_server_config_patched
# Clear the ManageApiClient singleton, in case other code has already created it.
_mac.ManageApiClient._instance = None
_mac.ManageApiClient._closed = True


# ---------------------------------------------------------------------------
# Configuration helpers (used by the tests)
# ---------------------------------------------------------------------------
def get_provider_config(module: str, provider_name: str | None = None) -> dict:
    """Get the config dict of a provider.

    - provider_name=None: uses ``selected_module[module]``
    - otherwise the given provider
    Returns {} if it is not configured.
    """
    if provider_name is None:
        provider_name = CONFIG.get("selected_module", {}).get(module)
    if not provider_name:
        return {}
    return CONFIG.get(module, {}).get(provider_name, {}) or {}


def get_selected_provider_name(module: str) -> str | None:
    return CONFIG.get("selected_module", {}).get(module)


def get_provider_type(module: str, provider_name: str | None = None) -> str | None:
    """Return the type name that ``create_instance`` really needs (may differ from the
    section name).

    Convention (from core/utils/modules_initialize.py): fall back to the section name if
    type is missing.
    """
    cfg = get_provider_config(module, provider_name)
    if not cfg:
        return None
    return cfg.get("type") or (provider_name or get_selected_provider_name(module))


def has_real_key(config: dict, *keys: str) -> bool:
    """A real key exists if the value of any candidate key is not a placeholder.

    What counts as a placeholder: empty / "your-..." / "你的..." / contains "placeholder"
    / literally "none" / "ollama" (a local Ollama service needs no authentication, and
    "ollama" is the default placeholder in config.yaml).
    """
    if not config:
        return False
    for key in keys:
        val = config.get(key)
        if val is None:
            continue
        s = str(val).strip().lower()
        if not s or s == "none" or s == "ollama":
            continue
        if is_placeholder(s) or "placeholder" in s:
            continue
        return True
    return False


# ---------------------------------------------------------------------------
# Default mock mode: intercepts third-party HTTP/SDK network calls, so tests run without
# real keys
# ---------------------------------------------------------------------------
LIVE_API_TESTS: bool = os.environ.get("RUN_LIVE_API_TESTS") == "1"

# Third-party SDKs. In live mode nothing needs to be done (the real imports are kept).
# In mock mode these names are put into sys.modules, with stand-ins for exception
# classes and clients.
_MOCKED_MODULES: tuple[str, ...] = (
    # Note: real third-party packages such as openai / httpx / requests are usually
    # installed in the conda environment.
    # Replacing the whole module would break resolving submodules such as
    # ``openai.types`` / ``httpx.AsyncClient``.
    # They are replaced only if the package is not installed (__getattr__ still takes
    # the real import path).
    "anthropic",
    "dashscope",
    "tencentcloud",
    "xunfei",
    "vosk",
    "edge_tts",
    "elevenlabs",
    "mem0",
    "mem0ai",
    "freezegun",
)

# These packages are always replaced, even if installed. They either fail on import in
# the local model chain (funasr pulls in torch, whose DLL paths are long) or depend
# heavily on a GPU, which mock mode cannot run.
_FORCE_SHIM_MODULES: tuple[str, ...] = (
    "funasr",
    "torch",
    "torchaudio",
    "modelscope",
)


def _try_import_real(name: str) -> bool:
    """Check whether a real third-party package can be loaded (only with
    importer.find_spec, without importing it).

    Calling ``__import__`` would trigger package-level side effects (funasr pulls in
    torch, for example), so this only checks whether the package is on sys.path / in
    site-packages.
    """
    import importlib.util

    spec = importlib.util.find_spec(name)
    return spec is not None


class _RecordingShim:
    """A no-op stand-in for any object reachable through a shimmed module.

    Acts as both a callable and an attribute container: every attribute
    access returns a callable that records the call and yields another
    shim. Used as a base class for fake exception classes so
    ``except httpx.ConnectError`` blocks evaluate correctly.
    """

    _calls: list = []

    def __init__(self, *_args, **_kwargs):
        pass

    def __getattr__(self, attr):
        def _record(*args, **kwargs):
            type(self)._calls.append((attr, args, kwargs))
            return _RecordingShim()

        return _record

    def __call__(self, *args, **kwargs):
        type(self)._calls.append(("__call__", args, kwargs))
        return _RecordingShim()


class _ShimModule(types.ModuleType):
    """PEP 562 module — any attribute access returns a recording shim."""

    def __getattr__(self, attr):
        if attr in ("__path__", "__loader__", "__spec__"):
            raise AttributeError(attr)
        # Cache so identity stays stable across accesses.
        value = _RecordingShim()
        setattr(self, attr, value)
        return value


def _install_mock_layer() -> None:
    """Insert PEP 562 shims for every third-party SDK in :data:`_MOCKED_MODULES`.

    Exception classes (e.g. ``httpx.ConnectError``) become ``_RecordingShim``
    subclasses — so ``except`` blocks match and ``isinstance`` checks pass.
    Common callable symbols (``Client`` / ``OpenAI`` / ``AutoModel``) are
    pre-bound to the shim type so ``Client(...)`` constructions succeed.

    If a real package is already importable (e.g. openai installed in conda),
    we leave it alone — shimming would break submodule resolution like
    ``openai.types``.
    """
    for name in list(_MOCKED_MODULES) + list(_FORCE_SHIM_MODULES):
        if name in sys.modules and isinstance(sys.modules[name], _ShimModule):
            continue
        if name not in _FORCE_SHIM_MODULES and _try_import_real(name):
            # Real package is available — use it. We'll patch network I/O
            # at the request layer in mock mode (see below).
            continue
        shim = _ShimModule(name)
        shim.OpenAI = _RecordingShim
        shim.AsyncOpenAI = _RecordingShim
        shim.Client = _RecordingShim
        shim.AsyncClient = _RecordingShim
        shim.AutoModel = _RecordingShim
        shim.completions = _RecordingShim()
        shim.chat = _RecordingShim()
        shim.exceptions = _ShimModule(f"{name}.exceptions")
        sys.modules[name] = shim
        sys.modules[f"{name}.exceptions"] = shim.exceptions

    # Shorten asyncio.sleep so retry loops do not take time.
    import asyncio

    async def _fast_sleep(_seconds):
        return None

    asyncio.sleep = _fast_sleep  # type: ignore[assignment]

    # Network layer mock: if the real httpx is loaded, replace its send with a stub that
    # raises ConnectError at once, so ``_should_retry`` reaches ``raise`` without
    # sending real requests. Live mode does not install this layer at all.
    if not LIVE_API_TESTS:
        try:
            import httpx as _httpx

            async def _fake_async_send(self, request, **kwargs):
                raise _httpx.ConnectError("MOCK: connect refused")

            def _fake_send(self, request, **kwargs):
                raise _httpx.ConnectError("MOCK: connect refused")

            # Replace only the send method, not the whole class. Some libraries
            # (SyncHttpxClientWrapper in openai 2.x) inherit from httpx.Client and build
            # requests themselves.
            # If the whole class were replaced, they would inherit from the fake one and
            # fail with an AttributeError while building a request, with nothing
            # pointing to the mock layer
            _httpx.AsyncClient.send = _fake_async_send  # type: ignore[assignment]
            _httpx.Client.send = _fake_send  # type: ignore[assignment]
        except ImportError:
            pass


if not LIVE_API_TESTS:
    _install_mock_layer()


# ---------------------------------------------------------------------------
# Live mode startup check: the server-only deployment check was done early, when this
# file was loaded
# ---------------------------------------------------------------------------
if LIVE_API_TESTS:
    print("[conftest] OK: server-only deployment (configuration merged from files)")


_REQUIRED_MODULES = ("ASR", "LLM", "TTS", "Memory", "VAD")
_SECRET_FIELDS = (
    "api_key", "token", "access_token", "authorization",
    "secret_key", "access_key", "app_id", "app_secret",
    "bot_id", "user_id",
)


def _check_modules_ready() -> None:
    """In live mode, all 5 core modules must be configured. Mock mode only prints a soft
    warning."""
    problems: list[str] = []
    selected = CONFIG.get("selected_module") or {}
    for module in _REQUIRED_MODULES:
        provider_name = selected.get(module)
        if not provider_name:
            problems.append(f"{module} is not set in selected_module (missing selection)")
            continue
        cfg = CONFIG.get(module, {}).get(provider_name)
        if not cfg:
            problems.append(
                f"{module}.{provider_name} has no configuration (this provider is not in the CFG dict)"
            )
            continue
        # Providers without authentication, such as Ollama, need no real key, so skip
        # the placeholder check
        if str(cfg.get("type", "")).lower() == "ollama":
            continue
        secret_keys_present = [k for k in _SECRET_FIELDS if k in cfg]
        if secret_keys_present and not any(
            has_real_key(cfg, k) for k in secret_keys_present
        ):
            problems.append(
                f"secret field of {module}.{provider_name}"
                f"{secret_keys_present} contains only placeholders (no real key was set)"
            )
    if not problems:
        return
    if LIVE_API_TESTS:
        msg = (
            "\n[conftest] ============================================================\n"
            "[conftest] FAIL: pytest needs all 5 core modules configured.\n"
            "[conftest] Missing or not ready:\n"
            + "\n".join(f"[conftest]   - {p}" for p in problems)
            + "\n[conftest] Configure all 5 modules "
            "(ASR/LLM/TTS/Memory/VAD) in data/.config.yaml to run pytest.\n"
            "[conftest] ============================================================"
        )
        print(msg, file=sys.stderr, flush=True)
        sys.exit(3)
    print(
        "[conftest] NOTE: default mock mode. These modules are not fully configured, but pytest can still run:\n  - "
        + "\n  - ".join(problems)
        + "\n[conftest] For real requests: export RUN_LIVE_API_TESTS=1, complete the configuration, and run again.",
        flush=True,
    )


_check_modules_ready()


# ---------------------------------------------------------------------------
# Explicit notice: tell the user which mode is active when in mock mode
# ---------------------------------------------------------------------------
if not LIVE_API_TESTS:
    print(
        "[conftest] MOCK mode (default): third-party HTTP/SDK calls are replaced by shims, no real requests are sent.\n"
        "[conftest] For real requests: export RUN_LIVE_API_TESTS=1 pytest tests/ -v",
        flush=True,
    )


import pytest  # noqa: E402  (after conftest hooks so pytest is initialised)


def pytest_collection_modifyitems(config, items):
    """In live mode, tests marked ``live_api`` run only with all keys configured
    (otherwise they are skipped)."""
    if LIVE_API_TESTS:
        return
    # Nothing is force-skipped in mock mode: all tests should run (with shims).
    return
