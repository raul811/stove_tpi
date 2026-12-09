import asyncio
import json
from pathlib import Path

from conftest import ROOT, advance, load


def test_trend_matches_known_slope():
    trend = load("trend").TrendCalculator(10)
    for i in range(130):                      # 650 s at -0.005 degC/s = -18 degC/h
        trend.add(64.5 - 0.005 * i * 5)
        advance(5)
    assert trend.per_hour == -18.0


def test_trend_needs_history_and_goes_stale():
    trend = load("trend").TrendCalculator(10)
    assert trend.per_hour is None
    for _ in range(3):
        trend.add(50)
        advance(5)
    assert trend.per_hour is None             # less than half a window of data
    advance(3600)
    assert trend.per_hour is None             # sensor stopped reporting


class FakeEntry:
    entry_id = "abc"
    data = {}
    options = {}


class FakeBus:
    def __init__(self):
        self.events = []

    def async_fire(self, name, data):
        self.events.append((name, data))


class FakeServices:
    def __init__(self):
        self.calls = []

    async def async_call(self, domain, service, data, blocking=False):
        self.calls.append((domain, service, data))


class FakeHass:
    def __init__(self):
        self.bus = FakeBus()
        self.services = FakeServices()


def _hub(options=None):
    entry = FakeEntry()
    entry.options = options or {}
    return load("hub").Hub(FakeHass(), entry), entry


def test_settings_defaults_clamp_and_live_apply():
    hub, _ = _hub({"max_water_temp": 62})
    assert hub.settings["max_water_temp"] == 62
    assert hub.settings["min_water_temp"] == 45
    hub.apply_options({"max_water_temp": 99})
    assert hub.settings["max_water_temp"] == 70          # clamped to the safe range


def test_suggestions_use_the_median():
    hub, _ = _hub()
    hub.events = [{"flue": f, "water": 57} for f in (75, 80, 70, 72, 78)]
    sug = hub.suggestions()
    assert sug["flue_low_temp"] == 85                    # median 75 + 10
    assert sug["refuel_water_temp"] == 60


def test_notification_event_always_fired_and_cooldown_applies():
    hub, _ = _hub({"notify_service": "notify.mobile_app_phone", "notify_events": ["add_logs"]})
    run = asyncio.run
    run(hub.async_notify("add_logs", "Stove", "add logs"))
    run(hub.async_notify("add_logs", "Stove", "add logs again"))     # inside the 30 minute cooldown
    run(hub.async_notify("overheating", "Stove", "hot"))             # kind not enabled
    names = [e[0] for e in hub.hass.bus.events]
    assert names == ["stove_tpi_notification"] * 3                   # the event is never skipped
    sent = [c for c in hub.hass.services.calls if c[0] == "notify"]
    assert len(sent) == 1 and sent[0][1] == "mobile_app_phone"       # only one message was sent


def test_no_service_means_event_only():
    hub, _ = _hub()
    asyncio.run(hub.async_notify("fire_out", "Stove", "out"))
    assert len(hub.hass.bus.events) == 1 and hub.hass.services.calls == []


def test_every_field_has_a_label_and_description_in_both_languages():
    for lang in ("en", "ro"):
        data = json.loads((ROOT / "translations" / f"{lang}.json").read_text(encoding="utf-8"))
        steps = {**data["config"]["step"], **data["options"]["step"]}
        for step_id, step in steps.items():
            if step_id == "init":
                continue
            assert set(step["data"]) == set(step["data_description"]), (lang, step_id)
            assert all(v.strip() for v in step["data"].values()), (lang, step_id)


def test_telegram_entities_and_chat_ids():
    hub, _ = _hub({
        "notify_service": "telegram_bot.send_message",
        "telegram_chat_ids": "12345, -100987",
        "notify_entities_list": ["notify.telegram_bot_chat"],
    })
    asyncio.run(hub.async_notify("add_logs", "🔥 Stove", "add logs"))
    calls = {(c[0], c[1]): c[2] for c in hub.hass.services.calls}
    tg = calls[("telegram_bot", "send_message")]
    assert tg["chat_id"] == [12345, -100987] and tg["title"] == "🔥 Stove"
    ent = calls[("notify", "send_message")]
    assert ent["entity_id"] == ["notify.telegram_bot_chat"] and ent["message"] == "add logs"


def test_phone_service_gets_no_chat_ids():
    hub, _ = _hub({"notify_service": "notify.mobile_app_phone", "telegram_chat_ids": "12345"})
    asyncio.run(hub.async_notify("fire_out", "Stove", "out"))
    (call,) = [c for c in hub.hass.services.calls]
    assert call[:2] == ("notify", "mobile_app_phone") and "chat_id" not in call[2]


def test_brand_images_exist():
    brand = ROOT / "brand"
    for name in ("icon.png", "icon@2x.png", "logo.png", "logo@2x.png"):
        assert (brand / name).is_file(), name


def test_silent_event_sends_no_message():
    hub, _ = _hub({"notify_service": "notify.mobile_app_phone"})
    asyncio.run(hub.async_notify("flue_high", "Stove", "back to normal", {"state": "normal"}, silent=True))
    assert len(hub.hass.bus.events) == 1 and hub.hass.services.calls == []


def test_high_temperature_alerts():
    """Edge event, reminder every 10 minutes, hysteresis, silent 'normal' event, 0 = off."""
    import ast
    import types
    from datetime import timedelta

    const = load("const")
    src = (ROOT / "climate.py").read_text(encoding="utf-8")
    cls = next(n for n in ast.parse(src).body if isinstance(n, ast.ClassDef))
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_check_high")
    ns = {"HIGH_HYSTERESIS": const.HIGH_HYSTERESIS, "HIGH_REMIND_S": const.HIGH_REMIND_S}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "x", "exec"), ns)

    sent = []
    obj = types.SimpleNamespace(
        _high={"flue": False, "water": False},
        _high_at={"flue": None, "water": None},
        _notify=lambda kind, message, silent=False, **d: sent.append((kind, silent, d["state"])),
    )
    check = lambda value, limit, now: ns["_check_high"](obj, "flue", "The flue gas temperature", value, limit, now)
    t0 = CLOCK_NOW()
    check(140, 150, t0)
    assert sent == []                                              # below the limit
    check(152, 150, t0)
    assert sent == [("flue_high", False, "high")]                  # rising edge
    check(155, 150, t0 + timedelta(minutes=2))
    assert len(sent) == 1                                          # no spam
    check(155, 150, t0 + timedelta(minutes=11))
    assert len(sent) == 2                                          # reminder after 10 minutes
    check(149, 150, t0 + timedelta(minutes=12))
    assert len(sent) == 2                                          # inside the 3 degree hysteresis
    check(146, 150, t0 + timedelta(minutes=13))
    assert sent[-1] == ("flue_high", True, "normal")               # silent 'back to normal'
    check(None, 150, t0 + timedelta(minutes=14))
    check(300, 0, t0 + timedelta(minutes=15))
    assert len(sent) == 3 and obj._high["flue"] is False           # limit 0 turns the alert off


def CLOCK_NOW():
    load("const")
    from conftest import CLOCK
    return CLOCK["now"]


def _ignition_checker():
    import ast
    import types
    from datetime import timedelta

    const = load("const")
    src = (ROOT / "climate.py").read_text(encoding="utf-8")
    cls = next(n for n in ast.parse(src).body if isinstance(n, ast.ClassDef))
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_check_ignition")
    ns = {"timedelta": timedelta, "FIRE_OUT_MIN_MINUTES": const.FIRE_OUT_MIN_MINUTES,
          "FIRE_START_HYSTERESIS": const.FIRE_START_HYSTERESIS}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "x", "exec"), ns)
    sent, saved = [], []
    hub = types.SimpleNamespace(last_fire_start=None, async_save=lambda: saved.append(1))
    hass = types.SimpleNamespace(async_create_task=lambda c: None)
    obj = types.SimpleNamespace(
        _fire_lit=None, _unlit_since=None, _start_flue=60.0, _start_trend=10.0, _min_w=45.0,
        _hub=hub, hass=hass, _notify=lambda kind, msg, **d: sent.append((kind, msg)),
    )
    return ns["_check_ignition"], obj, sent


def test_fire_started_with_flue_sensor():
    from datetime import timedelta
    check, obj, sent = _ignition_checker()
    t0 = CLOCK_NOW()
    check(obj, 20, 0, 22, t0)                                   # cold stove at start: learn only
    check(obj, 20, 0, 25, t0 + timedelta(minutes=5))
    check(obj, 20, 5, 70, t0 + timedelta(minutes=30))           # lit in the morning
    assert [k for k, _ in sent] == ["fire_started"] and "flue 70" in sent[0][1]
    check(obj, 60, 5, 150, t0 + timedelta(minutes=60))
    check(obj, 60, -5, 80, t0 + timedelta(minutes=90))          # fire low, still lit: no new event
    check(obj, 60, -5, 72, t0 + timedelta(minutes=95))
    assert len(sent) == 1
    check(obj, 50, -9, 40, t0 + timedelta(minutes=300))         # fire out
    check(obj, 50, -9, 70, t0 + timedelta(minutes=303))         # a flicker 3 minutes later is not a new start
    assert len(sent) == 1
    check(obj, 40, 0, 30, t0 + timedelta(minutes=400))
    check(obj, 40, 12, 75, t0 + timedelta(minutes=900))         # next morning
    assert len(sent) == 2


def test_fire_started_without_flue_sensor_uses_water_trend():
    from datetime import timedelta
    check, obj, sent = _ignition_checker()
    t0 = CLOCK_NOW()
    check(obj, 30, 0, None, t0)
    check(obj, 31, 3, None, t0 + timedelta(minutes=20))         # slow rise: not a fire yet
    assert sent == []
    check(obj, 33, 14, None, t0 + timedelta(minutes=40))
    assert len(sent) == 1 and "water rising 14" in sent[0][1]


def test_start_detection_can_be_switched_off():
    check, obj, sent = _ignition_checker()
    obj._start_flue = 0.0
    check(obj, 20, 0, 22, CLOCK_NOW())
    check(obj, 20, 5, 200, CLOCK_NOW())
    assert sent == [] and obj._fire_lit is None
