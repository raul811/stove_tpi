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
    ns = {}
    exec((ROOT / "const.py").read_text(encoding="utf-8"), ns)
    src = (ROOT / "config_flow.py").read_text(encoding="utf-8")
    exec(src[src.index("# Fields of the first setup form"):src.index("REQUIRED_ENTITIES")], ns)
    expected = {"user": ns["SETUP_FIELDS"], **ns["STEP_FIELDS"]}
    for lang in ("en", "ro"):
        data = json.loads((ROOT / "translations" / f"{lang}.json").read_text(encoding="utf-8"))
        steps = {**data["config"]["step"], **data["options"]["step"]}
        for step_id, keys in expected.items():
            step = steps[step_id]
            assert list(step["data"]) == list(keys), (lang, step_id)              # every field, same order
            assert set(step["data_description"]) == set(keys), (lang, step_id)
            assert all(v.strip() for v in step["data"].values()), (lang, step_id)
            assert all(v.strip() for v in step["data_description"].values()), (lang, step_id)
        kinds = data["selector"]["notify_kinds"]["options"]
        assert set(kinds) == set(ns["NOTIFY_KINDS"]), lang                        # every event kind has a name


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


def _extract(*names, **extra):
    """Pull methods out of the climate class so they can be tested without Home Assistant."""
    import ast
    from datetime import timedelta

    const = load("const")
    src = (ROOT / "climate.py").read_text(encoding="utf-8")
    cls = next(n for n in ast.parse(src).body if isinstance(n, ast.ClassDef))
    ns = {k: getattr(const, k) for k in dir(const) if k.isupper()}
    ns.update(timedelta=timedelta, **extra)
    for fn in cls.body:
        if isinstance(fn, ast.FunctionDef) and fn.name in names:
            fn.decorator_list = []
            exec(compile(ast.Module(body=[fn], type_ignores=[]), "x", "exec"), ns)
    return {n: ns[n] for n in names}


def test_high_temperature_alerts():
    """Warning: a message at once, a reminder every 30 minutes, hysteresis, silent 'normal', re-arm, 0 = off."""
    import types
    from datetime import timedelta

    check_high = _extract("_check_high")["_check_high"]
    sent = []
    obj = types.SimpleNamespace(
        _high={"flue": False, "water": False}, _high_remind=30.0,
        _high_last_msg={"flue": None, "water": None}, _high_first_at={"flue": None, "water": None},
        _notify=lambda kind, message, silent=False, **d: sent.append((kind, silent, d["state"], message)),
    )
    check = lambda value, limit, now: check_high(obj, "flue", "the flue gas", value, limit, now)
    t0 = CLOCK_NOW()
    m = lambda minutes: t0 + timedelta(minutes=minutes)
    brief = lambda: [(k, s, st) for k, s, st, _ in sent]
    check(140, 150, m(0))
    assert sent == []                                         # below the limit
    check(152, 150, m(1))
    assert brief() == [("flue_high", False, "high")]          # message at once
    check(155, 150, m(3))
    assert len(sent) == 1                                     # no spam
    check(149, 150, m(5))
    assert len(sent) == 1                                     # inside the 3 degree hysteresis
    check(146, 150, m(6))
    assert brief()[-1] == ("flue_high", True, "normal")       # silent 'back to normal'
    check(152, 150, m(12))
    assert brief()[-1] == ("flue_high", True, "high")         # up again within 30 minutes: event only
    check(153, 150, m(25))
    assert len(sent) == 3                                     # not yet 30 minutes since the first message
    check(153, 150, m(32))
    assert brief()[-1] == ("flue_high", False, "high") and "after 31 minutes" in sent[-1][3]   # reminder
    check(153, 150, m(50))
    assert len(sent) == 4
    check(153, 150, m(63))
    assert len(sent) == 5                                     # and every 30 minutes after that
    obj._high_remind = 60.0
    check(153, 150, m(100))
    assert len(sent) == 5                                     # a longer repeat setting is respected
    check(None, 150, m(110))
    check(300, 0, m(111))
    assert obj._high["flue"] is False                         # limit 0 turns the alert off


def test_cooling_zone_has_a_flue_guard_and_hysteresis():
    import types
    safety = _extract("_safety_state")["_safety_state"]
    vals = {"w": 50.0, "f": 150.0}
    trend = types.SimpleNamespace(per_hour=-25.0)
    obj = types.SimpleNamespace(
        _lock_on=lambda: False, _val=lambda e: vals[e], _water="w", _flue="f", _water_stale=lambda: False,
        _max_w=65.0, _release=3.0, _min_w=45.0, _cool_water=55.0, _cool_trend=-20.0, _flue_low=70.0,
        _trend=trend, _safety="ok",
    )
    assert safety(obj) == "ok"                                # strong fire: not dying, pump keeps running
    vals["f"] = 60.0
    assert safety(obj) == "cooling"                           # water falling and flue low
    obj._safety, trend.per_hour, vals["f"] = "cooling", -12.0, 80.0
    assert safety(obj) == "cooling"                           # hysteresis: stays until it really recovers
    trend.per_hour = -5.0
    assert safety(obj) == "ok"
    obj._safety, vals["w"] = "ok", 40.0
    assert safety(obj) == "cold"
    vals["w"] = 66.0
    assert safety(obj) == "hot"
    obj._safety, vals["w"] = "hot", 63.0
    assert safety(obj) == "hot"                               # overheat release margin
    vals["w"] = 61.0
    assert safety(obj) == "ok"


def test_fire_status_out_and_robust_add_logs():
    import types
    from datetime import timedelta
    status = _extract("_fire_status")["_fire_status"]
    state = {"peak": 140.0, "demand": True}
    obj = types.SimpleNamespace(
        _lock_on=lambda: False, _max_w=65.0, _min_w=45.0, _start_flue=60.0, _flue_low=70.0,
        _fire_status_value="burning", _cooldown_until=None, _low_since=None, _rearm_until=None,
        _recent_peak=lambda: state["peak"], _demand=lambda: state["demand"],
        _refuel_trend=-5.0, _refuel_water=58.0, _refuel_delay=10.0,
    )
    t0 = CLOCK_NOW()
    assert status(obj, 55.0, 0, 30.0, t0) == "out"                         # flue cold, water still warm
    assert status(obj, 40.0, 5, 75.0, t0) == "heating_up"                  # lit, water still cold
    assert status(obj, 40.0, 5, 30.0, t0) == "out"
    assert status(obj, 55.0, 0, 65.0, t0) == "burning"                     # low flue, but only just now
    assert status(obj, 55.0, 0, 65.0, t0 + timedelta(minutes=11)) == "add_logs"   # low for 10 minutes
    obj._low_since = None
    state["peak"] = 85.0
    assert status(obj, 55.0, 0, 65.0, t0 + timedelta(minutes=30)) == "burning"    # a fire that is just starting
    state["peak"] = 140.0
    obj._rearm_until = t0 + timedelta(minutes=60)
    assert status(obj, 55.0, 0, 65.0, t0 + timedelta(minutes=40)) == "burning"    # one alert per 30 minutes
    obj._rearm_until = None
    state["demand"] = False
    assert status(obj, 55.0, 0, 65.0, t0 + timedelta(minutes=50)) == "burning"    # house is warm
    assert status(obj, 66.0, 0, 120.0, t0) == "overheating"


def test_overheat_forecast():
    import types
    eta = _extract("_overheat_eta")["_overheat_eta"]
    obj = types.SimpleNamespace(_overheat_forecast=15.0, _max_w=65.0)
    assert eta(obj, 60.0, 20.0) == 15                         # 5 degrees at 20 C/h
    assert eta(obj, 50.0, 30.0) is None                       # too far from the limit to forecast
    assert eta(obj, 60.0, 5.0) is None                        # rising slowly
    assert eta(obj, 66.0, 20.0) is None                       # already over
    obj._overheat_forecast = 0.0
    assert eta(obj, 60.0, 20.0) is None                       # switched off


def test_daily_statistics_summary_and_chimney_counter():
    from datetime import datetime, timezone
    hub, _ = _hub()
    day1 = datetime(2026, 12, 8, 9, 0, tzinfo=timezone.utc)
    for i in range(120):                                      # two hours of burning, pump on half of it
        hub.tick_stats(day1, True, i % 2 == 0, 60 + i / 10, 100 + i, 1.0)
    hub.add_start()
    text = hub.summary_text()
    assert "burned 2.0 h" in text and "1 fire start" in text and "pump ran 1.0 h" in text and "max water 72" in text
    assert round(hub.chimney_min) == 120
    hub.tick_stats(datetime(2026, 12, 9, 9, 0, tzinfo=timezone.utc), False, False, 50, 40, 1.0)
    assert hub.yesterday["burn_min"] == 120 and hub.stats["burn_min"] == 0     # a new day starts
    assert round(hub.chimney_min) == 120                      # the chimney counter keeps counting
    hub.reset_chimney()
    assert hub.chimney_min == 0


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
    hub = types.SimpleNamespace(last_fire_start=None, async_save=lambda: saved.append(1), add_start=lambda: saved.append('start'))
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


def test_overheat_forecast_is_sent_once_per_heating_cycle():
    import types
    from datetime import timedelta
    fns = _extract("_overheat_eta", "_check_overheat_soon")
    sent = []
    obj = types.SimpleNamespace(
        _overheat_forecast=15.0, _max_w=65.0, _oh_latched=False, _oh_since=None, _overheat_eta_min=None,
        _notify=lambda kind, message, **d: sent.append(kind),
    )
    obj._overheat_eta = lambda w, tr: fns["_overheat_eta"](obj, w, tr)
    t0 = CLOCK_NOW()
    check = lambda w, tr, minutes: fns["_check_overheat_soon"](obj, w, tr, t0 + timedelta(minutes=minutes))
    check(60, 20, 0); check(60, 20, 4)
    assert sent == []                                   # the forecast has not held for 5 minutes yet
    check(60, 3, 4.5)                                   # a noisy trend value resets the timer
    check(60, 20, 5); check(61, 20, 11)
    assert sent == ["overheat_soon"]                    # sustained: sent
    for i in range(30):                                 # still rising, noisy: no second message
        check(62, 25 if i % 2 else 2, 12 + i)
    assert sent == ["overheat_soon"]
    check(48, 0, 60)                                    # cooled well below the limit: re-armed
    check(60, 20, 61); check(60, 20, 67)
    assert sent == ["overheat_soon", "overheat_soon"]


def test_fire_out_needs_ten_cold_minutes_and_a_burn_before():
    import types
    from datetime import timedelta
    track = _extract("_track_fire_out")["_track_fire_out"]
    sent = []
    obj = types.SimpleNamespace(_out_since=None, _out_sent=False, _was_lit=False, _notify=lambda kind, msg: sent.append(kind))
    t0 = CLOCK_NOW()
    m = lambda minutes: t0 + timedelta(minutes=minutes)
    track(obj, "out", m(0)); track(obj, "out", m(15))
    assert sent == []                                   # the stove was never lit: nothing to report
    track(obj, "burning", m(20))
    track(obj, "out", m(30)); track(obj, "burning", m(33))     # a flicker around 40 degrees
    track(obj, "out", m(40)); track(obj, "out", m(45))
    assert sent == []                                   # not yet 10 minutes
    track(obj, "out", m(52))
    assert sent == ["fire_out"]
    track(obj, "out", m(90))
    assert sent == ["fire_out"]                         # only once


def test_critical_water_alert_repeats_until_it_cools_down():
    import types
    from datetime import timedelta
    check = _extract("_check_critical")["_check_critical"]
    sent = []
    obj = types.SimpleNamespace(
        _water_critical=75.0, _critical_remind=10.0, _crit=False, _crit_first=None, _crit_last=None,
        _notify=lambda kind, msg, silent=False, **d: sent.append((silent, d["state"], msg)),
    )
    t0 = CLOCK_NOW()
    run = lambda w, tr, minutes: check(obj, w, tr, t0 + timedelta(minutes=minutes))
    run(74, 5, 0)
    assert sent == []                                            # below the limit
    run(76, 8, 1)
    assert len(sent) == 1 and sent[0][:2] == (False, "high")     # at once, with a real message
    run(77, 6, 5)
    assert len(sent) == 1                                        # not yet 10 minutes
    run(77, 4, 11)
    assert len(sent) == 2 and "not cooling down" in sent[1][2] and "10 minutes" in sent[1][2]
    run(77, 0, 21)
    assert len(sent) == 3                                        # every 10 minutes while it does not cool
    run(76.5, -10, 31)
    assert sent[-1][:2] == (True, "cooling")                     # cooling: no message, the event still fires
    run(73, -10, 33)
    assert sent[-1][:2] == (True, "cooling")                     # inside the 3 degree margin: still active
    run(71, -10, 34)
    assert sent[-1][:2] == (False, "normal") and obj._crit is False   # back below the limit: all-clear message
    run(76, 5, 40)
    assert sent[-1][:2] == (False, "high")                       # a new alert later starts again
    obj._water_critical = 0.0
    run(90, 5, 60)
    assert obj._crit is False                                    # limit 0 turns it off


def test_dashboard_card_matches_the_integration():
    """Every entity the card asks for exists in the integration, with the unique id the climate looks up."""
    import re
    ns = {}
    exec((ROOT / "const.py").read_text(encoding="utf-8"), ns)
    card_entities = ns["CARD_ENTITIES"]
    js = (ROOT / "www" / "stove-tpi-card.js").read_text(encoding="utf-8")
    used = set(re.findall(r'data-more="(\w+)"', js)) | set(re.findall(r'data-press="(\w+)"', js))
    used |= set(re.findall(r'this\._(?:num|str|on|rel|state)\("(\w+)"\)', js))
    used -= {"climate", "indoor"}                      # these two are the thermostat itself
    assert used <= set(card_entities), f"the card uses keys the integration does not publish: {used - set(card_entities)}"
    # every published entity is really created, under that unique id suffix
    sources = {p: (ROOT / f"{p}.py").read_text(encoding="utf-8") for p in ("sensor", "binary_sensor", "button")}
    for key, (platform, suffix) in card_entities.items():
        text = sources[platform]
        assert f'"{suffix}"' in text or f'_{suffix}"' in text, f"{key}: unique id suffix {suffix} not found in {platform}.py"
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    assert {"frontend", "http"} <= set(manifest["dependencies"])
    assert (ROOT / "www" / "stove-tpi-card.js").is_file()


def test_climate_supports_the_old_and_the_new_temperature_api():
    src = (ROOT / "climate.py").read_text(encoding="utf-8")
    assert "_NATIVE_API" in src
    for name in ("native_current_temperature", "native_target_temperature", "current_temperature", "target_temperature",
                 "_attr_native_temperature_unit", "_attr_temperature_unit"):
        assert name in src, name                       # both generations are implemented
    assert "_attr_native_target_temperature" not in src
    hacs = json.loads((ROOT.parent.parent / "hacs.json").read_text(encoding="utf-8"))
    year, month = (int(x) for x in hacs["homeassistant"].split(".")[:2])
    assert (year, month) < (2026, 11)                  # installable on Home Assistant before 2026.11


def test_readme_has_the_install_buttons_for_both_generations():
    readme = (ROOT.parent.parent / "README.md").read_text(encoding="utf-8")
    assert "my.home-assistant.io/redirect/marketplace_repository/?owner=raul811&repository=stove_tpi&category=integration" in readme
    assert "my.home-assistant.io/redirect/hacs_repository/?owner=raul811&repository=stove_tpi&category=integration" in readme
    assert "YOUR_GITHUB_USER" not in readme
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["documentation"] == "https://github.com/raul811/stove_tpi"
    assert manifest["version"] in readme or f"version-{manifest['version']}" in readme
