import sys
import threading
import time
import types
from pathlib import Path

import pytest

from core.utils import asr

_SERVER_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(autouse=True)
def _clean_cache():
    asr.clear_local_cache()
    yield
    asr.clear_local_cache()
    # clear_local_cache keeps build locks with refcount>0 (simulating concurrent use),
    # so clear everything between tests
    with asr._LOCAL_ASR_CACHE_LOCK:
        asr._LOCAL_ASR_BUILD_LOCKS.clear()


@pytest.fixture(autouse=True)
def _no_memory_gate(monkeypatch):
    """Tests for the cache and key rules ignore the host's memory. Tests with explicit
    stubs cover the thresholds."""
    monkeypatch.setattr(asr, "available_memory", lambda *a, **k: 8 * 1024**3)


class _Instance:
    pass


def _factory(store, cls=object):
    def build():
        store.append(cls())
        return store[-1]

    return build


def _get(cls, factory, config, delete_audio=True):
    return asr.cached_local_instance(cls, factory, (config, delete_audio), {})


def test_same_config_reuses_instance():
    created = []
    factory = _factory(created)
    config = {"model_dir": "/a"}
    assert _get("fun_local", factory, config) is _get("fun_local", factory, config)
    assert len(created) == 1


def test_key_covers_behavior_fields():
    """Fields that affect the model's behavior must give separate keys"""
    created = []
    factory = _factory(created)
    base = _get("fun_local", factory, {"model_dir": "/a", "language": "auto"})
    assert _get("fun_local", factory, {"model_dir": "/b", "language": "auto"}) is not base
    assert _get("fun_local", factory, {"model_dir": "/a", "language": "zh"}) is not base
    assert _get("fun_local", factory, {"model_dir": "/a", "language": "auto"}, False) is not base
    assert (
        _get("sherpa_onnx_local", factory, {"model_dir": "/a", "language": "auto"})
        is not base
    )
    sherpa = _get("sherpa_onnx_local", factory, {"model_dir": "/a", "model_type": "sense_voice"})
    assert (
        _get("sherpa_onnx_local", factory, {"model_dir": "/a", "model_type": "paraformer"})
        is not sherpa
    )


def test_omitted_default_matches_explicit_default():
    """Omitting a default and writing it out behave the same in the provider, so it may
    be loaded only once"""
    created = []
    factory = _factory(created)
    omitted = _get("fun_local", factory, {"model_dir": "/a"})
    explicit = _get("fun_local", factory, {"model_dir": "/a", "language": "auto"})
    assert omitted is explicit

    sherpa_omitted = _get("sherpa_onnx_local", factory, {"model_dir": "/s"})
    sherpa_explicit = _get(
        "sherpa_onnx_local", factory, {"model_dir": "/s", "model_type": "sense_voice"}
    )
    assert sherpa_omitted is sherpa_explicit
    assert len(created) == 2  # One fun_local + one sherpa


@pytest.mark.parametrize("blank", [None, "", "  "])
def test_blank_value_matches_omitted(blank):
    """An empty YAML value equals an omitted one, and both share one load"""
    created = []
    factory = _factory(created)
    omitted = _get("fun_local", factory, {"model_dir": "/a"})
    assert _get("fun_local", factory, {"model_dir": "/a", "language": blank}) is omitted

    sherpa = _get("sherpa_onnx_local", factory, {"model_dir": "/s"})
    assert (
        _get("sherpa_onnx_local", factory, {"model_dir": "/s", "model_type": blank})
        is sherpa
    )
    assert len(created) == 2


def test_extra_constructor_args_participate_in_key():
    """Different constructor arguments cannot share an instance"""
    created = []
    factory = _factory(created)
    base = asr.cached_local_instance("fun_local", factory, ({"model_dir": "/a"}, True), {})
    third = asr.cached_local_instance(
        "fun_local", factory, ({"model_dir": "/a"}, True, ["热词"]), {}
    )
    kwarg = asr.cached_local_instance(
        "fun_local", factory, ({"model_dir": "/a"}, True), {"hot_words": ["热词"]}
    )
    assert base is not third
    assert base is not kwarg


def test_key_ignores_fields_that_do_not_affect_the_model():
    """output_dir / api_key do not affect the model and should not trigger a reload"""
    created = []
    factory = _factory(created)
    a = _get("fun_local", factory, {"model_dir": "/a", "output_dir": "tmp/a"})
    b = _get("fun_local", factory, {"model_dir": "/a", "output_dir": "/data/b"})
    c = _get("fun_local", factory, {"model_dir": "/a", "api_key": "sk-x"})
    assert a is b is c
    assert len(created) == 1


def test_path_config_is_stable_across_calls():
    created = []
    factory = _factory(created)
    a = _get("fun_local", factory, {"model_dir": Path("/a")})
    b = _get("fun_local", factory, {"model_dir": Path("/a")})
    assert a is b
    assert len(created) == 1


class _BadStr:
    def __str__(self):
        raise ValueError("cannot stringify")


def test_unserializable_config_falls_back_to_new_instance():
    factory = _factory([])
    args = ({"model_dir": _BadStr()}, True)
    a = asr.cached_local_instance("fun_local", factory, args, {})
    b = asr.cached_local_instance("fun_local", factory, args, {})
    assert a is not b


def test_each_config_is_loaded_once_and_kept():
    """Each of several configurations stays loaded, and alternating connections do not
    reload"""
    created = []
    factory = _factory(created, _Instance)
    first = {c: _get("fun_local", factory, {"model_dir": c}) for c in ("/a", "/b", "/c")}
    for c in ("/a", "/b", "/c", "/a", "/b"):
        assert _get("fun_local", factory, {"model_dir": c}) is first[c]
    assert len(created) == 3
    assert len(asr._LOCAL_ASR_CACHE) == 3


def test_low_memory_still_loads_first_instance(monkeypatch):
    """There is no replacement for the first model: still try to load it when memory is
    below the reference value"""
    monkeypatch.setattr(asr, "available_memory", lambda *a, **k: int(3.2 * 1024**3))
    created = []
    factory = _factory(created, _Instance)
    assert _get("fun_local", factory, {"model_dir": "/a"}) is created[0]
    assert len(asr._LOCAL_ASR_CACHE) == 1


def test_low_memory_refuses_second_instance(monkeypatch):
    """Refuse a second one if an instance exists, to avoid running out of memory. It can
    load once memory is available again"""
    created = []
    factory = _factory(created, _Instance)
    assert _get("fun_local", factory, {"model_dir": "/a"}) is created[0]

    monkeypatch.setattr(asr, "available_memory", lambda *a, **k: int(3.2 * 1024**3))
    assert _get("fun_local", factory, {"model_dir": "/b"}) is None
    assert len(created) == 1
    assert len(asr._LOCAL_ASR_CACHE) == 1
    assert asr._LOCAL_ASR_BUILD_LOCKS == {}

    monkeypatch.setattr(asr, "available_memory", lambda *a, **k: 8 * 1024**3)
    assert _get("fun_local", factory, {"model_dir": "/b"}) is created[1]


def test_far_below_need_refuses_even_first_instance(monkeypatch):
    """Below the fixed lower limit: do not try even the first one, so loading is not cut
    off by the OOM killer"""
    monkeypatch.setattr(asr, "available_memory", lambda *a, **k: 300 * 1024**2)
    created = []
    factory = _factory(created, _Instance)
    assert _get("fun_local", factory, {"model_dir": "/a"}) is None
    assert created == []
    assert asr._LOCAL_ASR_CACHE == {}


def test_failed_build_releases_slot(monkeypatch):
    """The reservation must also be released if a build raises, or it counts as
    "loading" from then on"""
    monkeypatch.setattr(asr, "available_memory", lambda *a, **k: int(3.2 * 1024**3))

    def boom():
        raise RuntimeError("stub: loading failed")

    with pytest.raises(RuntimeError):
        _get("fun_local", boom, {"model_dir": "/a"})
    assert asr._LOCAL_ASR_LOADS_IN_FLIGHT == {}

    created = []
    assert _get("fun_local", _factory(created, _Instance), {"model_dir": "/b"}) is created[0]


def test_concurrent_keys_count_in_flight_build(monkeypatch):
    """Concurrent cold starts of different configurations: builds in progress must hold
    a reservation, or two 3.5GB models enter the factory at once"""
    monkeypatch.setattr(asr, "available_memory", lambda *a, **k: int(6.5 * 1024**3))
    loading = threading.Event()
    release = threading.Event()
    created = []

    def slow_factory():
        created.append(_Instance())
        loading.set()
        release.wait(5)
        return created[-1]

    results = {}

    def get(model_dir):
        results[model_dir] = _get(
            "fun_local", slow_factory, {"model_dir": model_dir}
        )

    first = threading.Thread(target=get, args=("/a",), daemon=True)
    first.start()
    assert loading.wait(5), "The first build did not enter the factory"

    second = threading.Thread(target=get, args=("/b",), daemon=True)
    second.start()
    second.join(5)
    release.set()
    first.join(5)

    assert results["/b"] is None, "The second one should be refused by the memory check"
    assert len(created) == 1, f"Both models were loaded at once: {len(created)}"
    assert len(asr._LOCAL_ASR_CACHE) == 1


def test_concurrent_keys_respect_each_provider_need(monkeypatch):
    """Reservations use each provider's own requirement: with 6.5GB, two sherpa builds
    should not count as two large models"""
    monkeypatch.setattr(asr, "available_memory", lambda *a, **k: int(6.5 * 1024**3))
    barrier = threading.Barrier(2)
    created = []
    lock = threading.Lock()

    def factory(model_dir):
        with lock:
            created.append(model_dir)
        time.sleep(0.2)  # Make the two builds really overlap
        return _Instance()

    def get(model_dir):
        barrier.wait(5)
        _get("sherpa_onnx_local", lambda: factory(model_dir), {"model_dir": model_dir})

    threads = [
        threading.Thread(target=get, args=(d,), daemon=True) for d in ("/s0", "/s1")
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)

    assert sorted(created) == ["/s0", "/s1"]


def test_first_instance_floor_is_fixed_not_derived(monkeypatch):
    """2GB available: the lower limit must refuse it (a limit of "half the reference
    value", 1.75GB, would let a 3.0GB model through)"""
    monkeypatch.setattr(asr, "available_memory", lambda *a, **k: 2 * 1024**3)
    created = []
    factory = _factory(created, _Instance)
    assert _get("fun_local", factory, {"model_dir": "/a"}) is None
    assert created == []
    assert asr._LOCAL_ASR_LOADS_IN_FLIGHT == {}


def test_sherpa_keeps_its_own_low_floor(monkeypatch):
    """sherpa has small weights, so 400MB still allows the first one. Under the same
    conditions fun_local is refused"""
    monkeypatch.setattr(asr, "available_memory", lambda *a, **k: 400 * 1024**2)
    created = []
    factory = _factory(created, _Instance)
    assert _get("fun_local", factory, {"model_dir": "/a"}) is None
    assert _get("sherpa_onnx_local", factory, {"model_dir": "/s"}) is created[0]


def test_unknown_provider_uses_fallback():
    """Providers missing from the table use the same fallback value, without failing on
    the lookup"""
    assert asr.memory_need_for("aliyun") == asr.min_free_for("aliyun")
    assert asr.memory_need_for("aliyun") == asr.MIN_FREE_MEMORY_FOR_MODEL


def test_memory_check_runs_once_per_config(monkeypatch):
    """The memory check runs only when actually loading. Cache hits do not read the
    memory again"""
    calls = []

    def fake_available(*a, **k):
        calls.append(1)
        return 8 * 1024**3

    monkeypatch.setattr(asr, "available_memory", fake_available)
    created = []
    factory = _factory(created, _Instance)
    _get("fun_local", factory, {"model_dir": "/a"})
    _get("fun_local", factory, {"model_dir": "/a"})
    _get("fun_local", factory, {"model_dir": "/b"})
    assert len(calls) == 2


def test_build_locks_are_recycled():
    """Build locks are deleted after use and do not pile up with the number of
    configurations"""
    factory = _factory([])
    for i in range(6):
        _get("fun_local", factory, {"model_dir": f"/m{i}"})
    assert len(asr._LOCAL_ASR_CACHE) == 6
    assert asr._LOCAL_ASR_BUILD_LOCKS == {}


def test_cache_hit_is_not_blocked_by_a_slow_build():
    started = threading.Event()
    build_done = threading.Event()

    def slow_factory():
        started.set()
        time.sleep(0.4)
        build_done.set()
        return _Instance()

    builder = threading.Thread(
        target=_get, args=("fun_local", slow_factory, {"model_dir": "/slow"})
    )
    builder.start()
    assert started.wait(2)

    created = []
    warm = _get("fun_local", _factory(created, _Instance), {"model_dir": "/warm"})
    hit = _get("fun_local", _factory(created, _Instance), {"model_dir": "/warm"})

    # Assert before join: join would set build_done to True
    assert hit is warm
    assert not build_done.is_set(), "A cache hit was blocked by the cold start of another key"
    builder.join(timeout=5)


def _install_fake_provider(monkeypatch, name, created):
    class FakeProvider:
        def __init__(self, *args, **kwargs):
            created.append((args, kwargs))

    monkeypatch.chdir(_SERVER_ROOT)
    monkeypatch.setitem(
        sys.modules,
        f"core.providers.asr.{name}",
        types.SimpleNamespace(ASRProvider=FakeProvider),
    )


def test_create_instance_caches_local_type(monkeypatch):
    """Positional and keyword arguments must map to the same key."""
    created = []
    _install_fake_provider(monkeypatch, "fun_local", created)
    config = {"model_dir": "/tmp/funasr"}
    first = asr.create_instance("fun_local", config, True)
    second = asr.create_instance("fun_local", dict(config), True)
    third = asr.create_instance("fun_local", config=dict(config), delete_audio_file=True)
    assert first is second is third
    assert len(created) == 1


def test_create_instance_does_not_cache_remote_type(monkeypatch):
    created = []
    _install_fake_provider(monkeypatch, "aliyun", created)
    config = {"api_key": "fake"}
    first = asr.create_instance("aliyun", config, True)
    assert first is not asr.create_instance("aliyun", config, True)
    assert len(created) == 2
