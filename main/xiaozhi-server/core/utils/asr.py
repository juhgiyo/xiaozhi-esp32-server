"""ASR instance factory and instance cache shared across connections (assembly layer)."""

import importlib
import json
import os
import sys
import threading
from contextlib import contextmanager
from enum import Enum

import psutil

from core.providers.asr.base import ASRProviderBase
from config.logger import setup_logging

TAG = __name__
logger = setup_logging()

# Local ASR whose instances can be shared: each call creates its own cache/stream. The
# vosk recognizer keeps state across calls.
LOCAL_ASR_TYPES = {"fun_local", "sherpa_onnx_local"}

# key -> instance. Each key is loaded only once and never evicted
_LOCAL_ASR_CACHE: dict = {}
_LOCAL_ASR_CACHE_LOCK = threading.Lock()
_LOCAL_ASR_BUILD_LOCKS: dict = {}  # key -> [Lock, reference count]
_LOCAL_ASR_LOADS_IN_FLIGHT: dict = {}  # class_name -> number of instances approved and being built
_KEY_FAILURES: dict = {}  # class_name -> total number of failures to generate a key
_KEY_FAILURE_LOCK = threading.Lock()
_KEY_FAILURE_WARN_EVERY = 100

_KEY_PARAM_NAMES = ("config", "delete_audio_file")

# Settings included in the key: only fields that affect model loading or inference
_KEY_FIELDS = {
    "fun_local": ("model_dir", "language"),
    "sherpa_onnx_local": ("model_dir", "model_type"),
}

# Provider defaults: a missing field equals an empty one. Keep in sync when provider
# defaults change
_KEY_DEFAULTS = {
    "fun_local": {"language": "auto"},
    "sherpa_onnx_local": {"model_type": "sense_voice"},
}


def _bind_args(args, kwargs) -> dict:
    """Normalize positional and keyword arguments to parameter name -> value."""
    bound = {}
    for index, value in enumerate(args):
        name = _KEY_PARAM_NAMES[index] if index < len(_KEY_PARAM_NAMES) else f"arg{index}"
        bound[name] = value
    for name, value in kwargs.items():
        bound.setdefault(name, value)
    return bound


def _norm(value):
    """Convert to a value that serializes consistently. Path and Enum use their real
    values in the key."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, os.PathLike):
        return os.fspath(value)
    if isinstance(value, Enum):
        return _norm(value.value)
    if isinstance(value, dict):
        return {str(k): _norm(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_norm(v) for v in value]
    return str(value)


def _key_config(class_name: str, config: dict) -> dict:
    """Get the values of the key fields. Missing and empty values both use the provider
    default."""
    fields = _KEY_FIELDS.get(class_name)
    if fields is None:
        return config
    defaults = _KEY_DEFAULTS.get(class_name, {})
    picked = {}
    for name in fields:
        value = config.get(name)
        if name in defaults and not (isinstance(value, str) and value.strip()):
            picked[name] = defaults[name]
        elif value is not None:
            picked[name] = value
    return picked


def _cache_key(class_name: str, args, kwargs):
    try:
        bound = _bind_args(args, kwargs)
        config = bound.pop("config", None)
        if not isinstance(config, dict):
            raise TypeError(f"config is not a dict: {type(config).__name__}")
        payload_config = _key_config(class_name, config)
        # The other constructor arguments are part of the key too (such as the hotword
        # list). Different settings cannot share an instance
        payload = [_norm(payload_config), _norm(bound)]
        return f"{class_name}:{json.dumps(payload, sort_keys=True)}"
    except Exception as exc:
        with _KEY_FAILURE_LOCK:
            count = _KEY_FAILURES.get(class_name, 0) + 1
            _KEY_FAILURES[class_name] = count
        if count == 1 or count % _KEY_FAILURE_WARN_EVERY == 0:
            logger.bind(tag=TAG).warning(
                f"Could not generate a cache key from the configuration of {class_name} ({count} times so far), "
                f"every connection will reload the model with this configuration: {exc!r}"
            )
        return None


def _label(key: str) -> str:
    """Convert a cache key to a readable label: type(model, distinguishing items)."""
    name, _, payload = key.partition(":")
    try:
        config, extra = json.loads(payload)
    except Exception:
        return name

    marks = [
        value
        for field in ("language", "model_type")
        if (value := config.get(field)) and value != "auto"
    ]
    if extra.get("delete_audio_file") is False:
        marks.append("keep-audio")
    detail = config.get("model_dir") or name
    if not marks:
        return f"{name}({detail})"
    return f"{name}({detail}, {'/'.join(map(str, marks))})"


def _lookup(key: str):
    with _LOCAL_ASR_CACHE_LOCK:
        return _LOCAL_ASR_CACHE.get(key)


@contextmanager
def _build_guard(key: str):
    """Load the same key one at a time. Locks are released by reference count."""
    with _LOCAL_ASR_CACHE_LOCK:
        entry = _LOCAL_ASR_BUILD_LOCKS.get(key)
        if entry is None:
            entry = [threading.Lock(), 0]
            _LOCAL_ASR_BUILD_LOCKS[key] = entry
        entry[1] += 1
    try:
        with entry[0]:
            yield
    finally:
        with _LOCAL_ASR_CACHE_LOCK:
            entry[1] -= 1
            if entry[1] == 0:
                _LOCAL_ASR_BUILD_LOCKS.pop(key, None)


# Fallback threshold for unknown providers
MIN_FREE_MEMORY_FOR_MODEL = 2 * 1024 * 1024 * 1024

# Reference values for loading each provider (weights + runtime, measured peak)
_LOCAL_ASR_MEMORY_NEED = {
    "fun_local": 3584 * 1024 * 1024,
    "sherpa_onnx_local": 512 * 1024 * 1024,
}

# Lower limit below which even the first instance is refused (measured fun_local peak:
# 3.0 GB)
_LOCAL_ASR_MIN_FREE = {
    "fun_local": 3072 * 1024 * 1024,
    "sherpa_onnx_local": 256 * 1024 * 1024,
}


def memory_need_for(class_name: str) -> int:
    """Approximate free memory needed to load this provider."""
    return _LOCAL_ASR_MEMORY_NEED.get(class_name, MIN_FREE_MEMORY_FOR_MODEL)


def min_free_for(class_name: str) -> int:
    """Fixed lower limit below which even the first instance is refused."""
    return _LOCAL_ASR_MIN_FREE.get(class_name, MIN_FREE_MEMORY_FOR_MODEL)


def available_memory():
    """Memory available now (available, not total). Returns None if it cannot be read."""
    try:
        return psutil.virtual_memory().available
    except Exception as exc:
        logger.bind(tag=TAG).warning(f"Failed to get system memory information, skipping the memory check: {exc}")
        return None


def _pending_need() -> int:
    """Memory needed by builds in progress that available does not show yet (the caller
    holds the cache lock)."""
    return sum(
        memory_need_for(name) * count for name, count in _LOCAL_ASR_LOADS_IN_FLIGHT.items()
    )


def _try_reserve_load(class_name: str, label: str) -> bool:
    """The check and the reservation happen under one lock. The first instance uses the
    lower limit. Additional ones use the full requirement plus reservations in progress."""
    need = memory_need_for(class_name)
    free = available_memory()
    with _LOCAL_ASR_CACHE_LOCK:
        if free is None:
            required = None
        elif _LOCAL_ASR_CACHE or _LOCAL_ASR_LOADS_IN_FLIGHT:
            # The usage of existing instances already shows in available, so only
            # subtract builds in progress
            required = need + _pending_need()
        else:
            required = min_free_for(class_name)
        allowed = required is None or free >= required
        if allowed:
            _LOCAL_ASR_LOADS_IN_FLIGHT[class_name] = (
                _LOCAL_ASR_LOADS_IN_FLIGHT.get(class_name, 0) + 1
            )

    if not allowed:
        logger.bind(tag=TAG).error(
            f"Refused to load {label}: available memory {free / 1024**2:.0f} MB is below the required "
            f"{required / 1024**2:.0f} MB"
        )
        return False
    if required is not None and free < need:
        logger.bind(tag=TAG).warning(
            f"Only {free / 1024**2:.0f} MB of memory is available, below the reference value of {need / 1024**2:.0f} MB, "
            f"loading {label} may fail or run out of memory"
        )
    return True


def _release_load_slot(class_name: str):
    with _LOCAL_ASR_CACHE_LOCK:
        remaining = _LOCAL_ASR_LOADS_IN_FLIGHT.get(class_name, 0) - 1
        if remaining > 0:
            _LOCAL_ASR_LOADS_IN_FLIGHT[class_name] = remaining
        else:
            _LOCAL_ASR_LOADS_IN_FLIGHT.pop(class_name, None)


def cached_local_instance(class_name: str, factory, args, kwargs):
    """Reuse local ASR instances by type + model configuration. Other types always get a
    new instance."""
    key = _cache_key(class_name, args, kwargs)
    if key is None:
        return factory()

    label = _label(key)
    instance = _lookup(key)
    if instance is not None:
        logger.bind(tag=TAG).info(f"Reusing the loaded local ASR instance: {label}")
        return instance

    with _build_guard(key):
        # Only one thread loads each key. The others wait here and then hit the cache
        instance = _lookup(key)
        if instance is not None:
            logger.bind(tag=TAG).info(f"Reusing the loaded local ASR instance: {label}")
            return instance
        if not _try_reserve_load(class_name, label):
            return None
        try:
            instance = factory()
            with _LOCAL_ASR_CACHE_LOCK:
                _LOCAL_ASR_CACHE[key] = instance
        finally:
            _release_load_slot(class_name)
        logger.bind(tag=TAG).info(f"Local ASR loaded, shared by later connections: {label}")
        return instance


def clear_local_cache():
    """Clear the cache (for tests only). Build locks that are still being waited on are
    kept."""
    with _LOCAL_ASR_CACHE_LOCK:
        _LOCAL_ASR_CACHE.clear()
        _LOCAL_ASR_LOADS_IN_FLIGHT.clear()
        for key in [k for k, e in _LOCAL_ASR_BUILD_LOCKS.items() if e[1] == 0]:
            _LOCAL_ASR_BUILD_LOCKS.pop(key, None)
    with _KEY_FAILURE_LOCK:
        _KEY_FAILURES.clear()


def create_instance(class_name: str, *args, **kwargs) -> ASRProviderBase:
    """Factory method that creates an ASR instance"""
    if os.path.exists(os.path.join('core', 'providers', 'asr', f'{class_name}.py')):
        lib_name = f'core.providers.asr.{class_name}'
        if lib_name not in sys.modules:
            sys.modules[lib_name] = importlib.import_module(f'{lib_name}')

        def _build():
            return sys.modules[lib_name].ASRProvider(*args, **kwargs)

        if class_name in LOCAL_ASR_TYPES:
            return cached_local_instance(class_name, _build, args, kwargs)
        return _build()

    raise ValueError(f"Unsupported ASR type: {class_name}. Check that type is set correctly in its configuration")
