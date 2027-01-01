/*
 * Stove TPI card - a dashboard card for the Stove TPI Controller integration.
 * Served by the integration itself, nothing to install or add as a resource.
 *
 *   type: custom:stove-tpi-card
 *   entity: climate.stove          # the thermostat of the integration
 *
 * Options (all optional): name, show_scene, show_gauges, show_stats, show_buttons
 */
const CARD_VERSION = "2.9.1";

const STRINGS = {
  en: {
    stove: "Stove", mode_heat: "Heat", off: "Off", now: "now", target: "target",
    status: { out: "Out", heating_up: "Lighting up", burning: "Burning", add_logs: "Add logs!", overheating: "Overheating", unknown: "Unknown" },
    water_jacket: "WATER JACKET", flue: "FLUE", pump: "PUMP", radiators: "Radiators", outdoor: "Outdoor", indoor: "Indoor",
    gauge_water: "Water jacket", gauge_flue: "Flue gas",
    trend: "Water trend", pump_now: "Pump", zone: "Safety zone", logs_eta: "Logs needed in", overheat_eta: "Overheat in",
    burn_today: "Burned today", pump_today: "Pump today", max_today: "Max today", starts: "Fire starts", logs_today: "Logs today",
    chimney: "Chimney", last_logs: "Last logs", last_fire: "Last fire", heat_delivered: "Heat delivered",
    btn_logs: "Logs added", btn_chimney: "Chimney cleaned", confirm_chimney: "Reset the chimney burning hours?",
    b_add_logs: "Add logs now", b_critical: "CRITICAL: water temperature", b_high: "Warning: water temperature is high",
    b_esp: "ESP safe mode: the pump is forced on", b_sensor: "Water sensor problem: the pump is forced on",
    b_flue: "Warning: flue gas temperature is high",
    zones: { ok: "OK", hot: "Hot", cold: "Cold", cooling: "Cooling" },
    reasons: { "tpi": "Thermostat", "overheat protection": "Overheat protection", "water sensor failed": "Water sensor failed",
      "ESP safety lock active": "ESP safety lock", "water too cold": "Water too cold", "stove cooling down": "Stove cooling down",
      "pump exercise": "Pump exercise", "off": "Off", "indoor/outdoor sensor unavailable": "Room sensor unavailable" },
    min: "min", h: "h",
  },
  ro: {
    stove: "Soba", mode_heat: "Încălzire", off: "Oprit", now: "acum", target: "țintă",
    status: { out: "Stinsă", heating_up: "Se aprinde", burning: "Arde", add_logs: "Pune lemne!", overheating: "Supraîncălzire", unknown: "Necunoscut" },
    water_jacket: "CĂMAȘĂ APĂ", flue: "COȘ", pump: "POMPĂ", radiators: "Calorifere", outdoor: "Exterior", indoor: "Interior",
    gauge_water: "Cămașa de apă", gauge_flue: "Gaze coș",
    trend: "Tendință apă", pump_now: "Pompa", zone: "Zonă siguranță", logs_eta: "Lemne peste", overheat_eta: "Supraîncălzire în",
    burn_today: "Ars azi", pump_today: "Pompa azi", max_today: "Maxim azi", starts: "Aprinderi", logs_today: "Lemne azi",
    chimney: "Coș", last_logs: "Ultimele lemne", last_fire: "Ultimul foc", heat_delivered: "Căldură livrată",
    btn_logs: "Lemne adăugate", btn_chimney: "Coș curățat", confirm_chimney: "Resetezi orele de ardere ale coșului?",
    b_add_logs: "Pune lemne acum", b_critical: "CRITIC: temperatura apei", b_high: "Avertizare: temperatura apei este ridicată",
    b_esp: "Mod siguranță ESP: pompa este forțată", b_sensor: "Problemă senzor apă: pompa este forțată",
    b_flue: "Avertizare: temperatura gazelor din coș este ridicată",
    zones: { ok: "OK", hot: "Fierbinte", cold: "Rece", cooling: "Se răcește" },
    reasons: { "tpi": "Termostat", "overheat protection": "Protecție supraîncălzire", "water sensor failed": "Senzor apă defect",
      "ESP safety lock active": "Blocare siguranță ESP", "water too cold": "Apa e prea rece", "stove cooling down": "Soba se răcește",
      "pump exercise": "Exercițiu pompă", "off": "Oprit", "indoor/outdoor sensor unavailable": "Senzor cameră indisponibil" },
    min: "min", h: "h",
  },
};

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const isNum = (v) => v !== null && v !== undefined && !Number.isNaN(v);
const fmt = (v, d = 1) => (isNum(v) ? Number(v).toFixed(d) : "–");

function hexToRgb(h) { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
function mixStops(stops, t) {
  if (t <= stops[0][0]) return stops[0][1];
  for (let i = 1; i < stops.length; i++) {
    if (t <= stops[i][0]) {
      const [t0, c0] = stops[i - 1], [t1, c1] = stops[i];
      const k = (t - t0) / (t1 - t0), a = hexToRgb(c0), b = hexToRgb(c1);
      return `rgb(${a.map((x, j) => Math.round(x + (b[j] - x) * k)).join(",")})`;
    }
  }
  return stops[stops.length - 1][1];
}
const WATER_STOPS = [[20, "#2f7fd8"], [40, "#2aa9c4"], [55, "#e8b13a"], [65, "#f0762c"], [76, "#e0332a"]];
const waterColor = (t) => mixStops(WATER_STOPS, isNum(t) ? t : 20);

function polar(cx, cy, r, deg) { const a = (deg * Math.PI) / 180; return [cx + r * Math.cos(a), cy - r * Math.sin(a)]; }
function arcPath(cx, cy, r, a0, a1) {
  const [x0, y0] = polar(cx, cy, r, a0), [x1, y1] = polar(cx, cy, r, a1);
  return `M${x0.toFixed(2)} ${y0.toFixed(2)} A${r} ${r} 0 ${Math.abs(a0 - a1) > 180 ? 1 : 0} 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`;
}

/* Flame outlines (drawn inside the glass of the stove door, origin at the bottom centre) */
const FLAME_OUTER = "M0,0 C-26,0 -30,-22 -20,-40 C-16,-30 -10,-28 -8,-34 C-10,-52 0,-62 4,-74 C12,-60 26,-44 24,-24 C24,-10 14,0 0,0 Z";
const FLAME_MID = "M0,0 C-17,0 -19,-14 -12,-26 C-9,-19 -5,-18 -4,-23 C-5,-34 1,-40 3,-48 C8,-38 17,-28 15,-15 C15,-6 9,0 0,0 Z";
const FLAME_INNER = "M0,0 C-9,0 -10,-8 -6,-15 C-4,-11 -2,-10 -2,-13 C-2,-19 1,-22 2,-27 C5,-21 9,-16 8,-9 C8,-3 5,0 0,0 Z";

const CSS = `
  :host { display: block; }
  ha-card { overflow: hidden; padding: 0; }
  .wrap { padding: 12px 12px 14px; display: flex; flex-direction: column; gap: 12px; }
  .head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; cursor: pointer; }
  .title { font-size: 1.15em; font-weight: 600; color: var(--primary-text-color); }
  .temps { color: var(--secondary-text-color); font-size: .9em; margin-top: 2px; white-space: nowrap; }
  .temps b { color: var(--primary-text-color); font-size: 1.35em; font-weight: 600; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; justify-content: flex-end; }
  .chip { border-radius: 14px; padding: 3px 10px; font-size: .82em; font-weight: 600; background: var(--secondary-background-color, #eee);
          color: var(--primary-text-color); white-space: nowrap; }
  .chip.s-burning, .chip.s-heating_up { background: #f0762c; color: #fff; }
  .chip.s-add_logs { background: #ffb300; color: #1d1d1d; animation: pulse 1.4s ease-in-out infinite; }
  .chip.s-overheating { background: #e0332a; color: #fff; animation: pulse 1s ease-in-out infinite; }
  .chip.s-out { background: #5c6b7a; color: #fff; }
  .chip.mode-heat { background: #2d6cdf; color: #fff; }
  .chip.preset { text-transform: capitalize; }
  .chip[hidden] { display: none; }
  .banners { display: flex; flex-direction: column; gap: 6px; }
  .banner { border-radius: 10px; padding: 9px 12px; font-weight: 600; font-size: .92em; display: flex; align-items: center; gap: 8px; }
  .banner[hidden] { display: none; }
  .banner.crit { background: #d32f2f; color: #fff; animation: pulse 1s ease-in-out infinite; }
  .banner.warn { background: #ffb300; color: #1d1d1d; }
  .banner.info { background: #ef6c00; color: #fff; }
  .banner.esp { background: #6a1b9a; color: #fff; }
  .scene svg { width: 100%; height: auto; display: block; border-radius: 12px; }
  .scene .tag { cursor: pointer; }
  .gauges { display: flex; gap: 8px; }
  .gauges .g { flex: 1; min-width: 0; cursor: pointer; text-align: center; }
  .gauges svg { width: 100%; height: auto; display: block; }
  .gl { font-size: .8em; color: var(--secondary-text-color); margin-top: 0; }
  .tiles { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .tile { background: var(--secondary-background-color, #f2f2f2); border-radius: 10px; padding: 8px 10px; cursor: pointer; min-width: 0; }
  .tile[hidden] { display: none; }
  .tile .l { font-size: .74em; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tile .v { font-size: 1.02em; font-weight: 600; color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tile .v small { font-weight: 400; color: var(--secondary-text-color); }
  .tile .v small.blk { display: block; font-size: .78em; white-space: normal; line-height: 1.2; }
  .btns { display: flex; gap: 8px; }
  .btn { flex: 1; border: 0; border-radius: 12px; padding: 13px 8px; font-size: .98em; font-weight: 700; cursor: pointer; color: #fff;
         background: #ef6c00; font-family: inherit; transition: transform .1s, filter .2s; }
  .btn.clean { background: #546e7a; }
  .btn:active { transform: scale(.96); }
  .btn[hidden] { display: none; }
  .btn.done { filter: brightness(1.3); }
  [hidden] { display: none !important; }
  @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .65; } }
  @keyframes flick { 0%, 100% { transform: scale(1, 1) skewX(0); } 25% { transform: scale(.96, 1.07) skewX(2deg); }
                     50% { transform: scale(1.04, .94) skewX(-2deg); } 75% { transform: scale(.98, 1.05) skewX(1deg); } }
  @keyframes spin { to { transform: rotate(360deg); } }
  @keyframes flow { to { stroke-dashoffset: -32; } }
  @keyframes flowback { to { stroke-dashoffset: 32; } }
  @keyframes wisp { 0% { transform: translateY(0); opacity: 0; } 20% { opacity: .5; } 100% { transform: translateY(-26px); opacity: 0; } }
  .flame { transform-box: fill-box; transform-origin: 50% 100%; animation: flick var(--fs, .9s) ease-in-out infinite; }
  .flame.f2 { animation-duration: calc(var(--fs, .9s) * .8); animation-delay: -.3s; }
  .flame.f3 { animation-duration: calc(var(--fs, .9s) * .65); animation-delay: -.5s; }
  .impeller { transform-box: fill-box; transform-origin: 50% 50%; }
  .running .impeller { animation: spin 1.1s linear infinite; }
  .running .flowfwd { animation: flow .9s linear infinite; opacity: .85; }
  .running .flowrev { animation: flowback .9s linear infinite; opacity: .85; }
  .flowfwd, .flowrev { opacity: 0; }
  .lit .wisp { animation: wisp 3.2s ease-out infinite; }
  .lit .wisp.w2 { animation-delay: -1.1s; } .lit .wisp.w3 { animation-delay: -2.2s; }
  .wisp { opacity: 0; }
  .needle { transition: transform 1s ease; }
`;

const TEMPLATE = (s) => `
<style>${CSS}</style>
<ha-card>
 <div class="wrap">
  <div class="head" data-more="climate">
    <div><div class="title" data-b="title"></div>
      <div class="temps"><b data-b="indoor">–</b> <span data-b="target"></span></div></div>
    <div class="chips"><span class="chip" data-b="mode"></span><span class="chip preset" data-b="preset"></span><span class="chip" data-b="status"></span></div>
  </div>
  <div class="banners">
    <div class="banner crit" data-b="b_critical" hidden>🆘 <span></span></div>
    <div class="banner esp" data-b="b_esp" hidden>🛡️ <span></span></div>
    <div class="banner warn" data-b="b_sensor" hidden>⚠️ <span></span></div>
    <div class="banner warn" data-b="b_high" hidden>♨️ <span></span></div>
    <div class="banner warn" data-b="b_flue" hidden>🔥 <span></span></div>
    <div class="banner info" data-b="b_add_logs" hidden>🪵 <span></span></div>
  </div>
  <div class="scene" data-sec="scene">
   <svg viewBox="0 0 360 262" data-b="scene" xmlns="http://www.w3.org/2000/svg" role="img">
    <defs>
      <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#262d3b"/><stop offset="1" stop-color="#141821"/></linearGradient>
      <linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#303744"/><stop offset="1" stop-color="#1b1f28"/></linearGradient>
      <linearGradient id="iron" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#555b65"/><stop offset=".18" stop-color="#2a2e35"/><stop offset=".8" stop-color="#1a1d22"/><stop offset="1" stop-color="#3b4048"/></linearGradient>
      <linearGradient id="pipe" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#6a707a"/><stop offset=".35" stop-color="#3a3f47"/><stop offset=".7" stop-color="#23262c"/><stop offset="1" stop-color="#4a4f58"/></linearGradient>
      <linearGradient id="jacket" x1="0" y1="0" x2="0" y2="1"><stop data-b="jw1" offset="0" stop-color="#2f7fd8"/><stop data-b="jw2" offset="1" stop-color="#2f7fd8"/></linearGradient>
      <linearGradient id="jacketShine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity=".35"/><stop offset=".35" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".3"/></linearGradient>
      <linearGradient id="radiator" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#e9edf2"/><stop offset=".5" stop-color="#cfd6de"/><stop offset="1" stop-color="#aab3bd"/></linearGradient>
      <linearGradient id="flameG" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#ffd54a"/><stop offset=".45" stop-color="#ff8c1a"/><stop offset="1" stop-color="#e53b13"/></linearGradient>
      <linearGradient id="glassBg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#15100d"/><stop offset="1" stop-color="#3a1d0e"/></linearGradient>
      <radialGradient id="glow" cx=".5" cy=".85" r=".7"><stop offset="0" stop-color="#ff9a2e" stop-opacity=".95"/><stop offset="1" stop-color="#ff5a1a" stop-opacity="0"/></radialGradient>
      <radialGradient id="floorGlow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ff8a2a" stop-opacity=".55"/><stop offset="1" stop-color="#ff8a2a" stop-opacity="0"/></radialGradient>
      <clipPath id="glassClip"><rect x="62" y="126" width="64" height="60" rx="3"/></clipPath>
      <filter id="blur2"><feGaussianBlur stdDeviation="2"/></filter>
    </defs>
    <rect width="360" height="262" fill="url(#bg)"/>
    <rect y="232" width="360" height="30" fill="url(#floor)"/>
    <rect y="231" width="360" height="2" fill="#3d4655"/>
    <ellipse data-b="floorglow" cx="95" cy="240" rx="80" ry="9" fill="url(#floorGlow)" opacity="0"/>

    <!-- water jacket tank (behind the stove) -->
    <g data-more="water_temperature" class="tag">
      <rect x="138" y="100" width="48" height="118" rx="11" fill="url(#jacket)" stroke="#0d1117" stroke-width="2"/>
      <rect x="138" y="100" width="48" height="118" rx="11" fill="url(#jacketShine)"/>
      <path d="M146 150 q6 -4 12 0 t12 0 t12 0" fill="none" stroke="#fff" stroke-opacity=".25" stroke-width="1.5"/>
      <path d="M146 176 q6 -4 12 0 t12 0 t12 0" fill="none" stroke="#fff" stroke-opacity=".18" stroke-width="1.5"/>
      <circle cx="148" cy="112" r="2" fill="#9aa3ad"/><circle cx="176" cy="112" r="2" fill="#9aa3ad"/>
      <circle cx="148" cy="206" r="2" fill="#9aa3ad"/><circle cx="176" cy="206" r="2" fill="#9aa3ad"/>
      <rect x="159" y="92" width="10" height="10" rx="2" fill="#7b838d" stroke="#0d1117"/>
      <circle cx="164" cy="97" r="2.6" fill="#ffcc33" data-b="jacketLed"/>
    </g>

    <!-- pipes -->
    <g data-b="pipes">
      <path d="M184 126 H278" stroke="#0d1117" stroke-width="11" fill="none" stroke-linecap="round"/>
      <path data-b="supply" d="M184 126 H278" stroke="#c0392b" stroke-width="8" fill="none" stroke-linecap="round"/>
      <path d="M184 123.5 H278" stroke="#fff" stroke-opacity=".28" stroke-width="2" fill="none"/>
      <path class="flowfwd" d="M186 126 H276" stroke="#fff" stroke-width="2.6" stroke-dasharray="6 10" fill="none"/>
      <path d="M186 196 H278" stroke="#0d1117" stroke-width="11" fill="none" stroke-linecap="round"/>
      <path d="M186 196 H278" stroke="#2f6fb5" stroke-width="8" fill="none" stroke-linecap="round"/>
      <path d="M186 193.5 H278" stroke="#fff" stroke-opacity=".28" stroke-width="2" fill="none"/>
      <path class="flowrev" d="M276 196 H186" stroke="#fff" stroke-width="2.6" stroke-dasharray="6 10" fill="none"/>
    </g>

    <!-- stove: legs, body, top plate, door -->
    <g>
      <rect x="46" y="212" width="9" height="20" rx="2" fill="#1a1d22"/><rect x="132" y="212" width="9" height="20" rx="2" fill="#1a1d22"/>
      <rect x="38" y="104" width="112" height="112" rx="9" fill="url(#iron)" stroke="#0d0f12" stroke-width="2"/>
      <rect x="31" y="95" width="126" height="13" rx="4" fill="#2d3138" stroke="#0d0f12" stroke-width="2"/>
      <rect x="35" y="96.5" width="118" height="3" rx="1.5" fill="#fff" opacity=".12"/>
      <rect x="54" y="118" width="80" height="76" rx="7" fill="#0d0f12" stroke="#6b717b" stroke-width="3"/>
      <rect x="62" y="126" width="64" height="60" rx="3" fill="url(#glassBg)"/>
      <g clip-path="url(#glassClip)">
        <ellipse data-b="glow" cx="94" cy="186" rx="40" ry="44" fill="url(#glow)" opacity="0"/>
        <ellipse cx="82" cy="182" rx="17" ry="5.5" fill="#4a2a14" stroke="#2a1608"/>
        <ellipse cx="106" cy="181" rx="18" ry="5.5" fill="#563118" stroke="#2a1608"/>
        <ellipse data-b="embers" cx="94" cy="183" rx="26" ry="3.5" fill="#ff6a1a" opacity=".2" filter="url(#blur2)"/>
        <g data-b="flames" transform="translate(94 184)" opacity="0">
          <g data-b="flameScale" style="transform: scale(1)">
            <path class="flame f1" d="${FLAME_OUTER}" fill="url(#flameG)"/>
            <path class="flame f2" d="${FLAME_MID}" fill="#ffb02e" opacity=".95"/>
            <path class="flame f3" d="${FLAME_INNER}" fill="#fff1a8"/>
          </g>
        </g>
      </g>
      <path d="M62 126 L98 126 L62 168 Z" fill="#fff" opacity=".06"/>
      <rect x="137" y="148" width="4" height="22" rx="2" fill="#9aa1ab"/>
      <rect x="58" y="198" width="72" height="12" rx="2" fill="#16181c" stroke="#3a3f47"/>
      <rect x="86" y="202" width="16" height="3" rx="1.5" fill="#6b717b"/>
    </g>

    <!-- chimney pipe and flue sensor -->
    <g class="lit" data-b="chimney">
      <rect x="84" y="0" width="24" height="98" fill="url(#pipe)" stroke="#0d0f12" stroke-width="1.5"/>
      <rect x="81" y="44" width="30" height="5" rx="1.5" fill="#4a4f58" stroke="#0d0f12"/>
      <rect x="81" y="76" width="30" height="5" rx="1.5" fill="#4a4f58" stroke="#0d0f12"/>
      <rect x="79" y="90" width="34" height="9" rx="2" fill="#2d3138" stroke="#0d0f12"/>
      <g class="tag" data-more="flue_temperature">
        <rect x="108" y="56" width="9" height="6" rx="1.5" fill="#7b838d" stroke="#0d1117"/>
        <circle cx="119" cy="59" r="3" fill="#ff7043" data-b="flueLed"/>
        <line data-b="flueLine" x1="78" y1="52" x2="84" y2="52" stroke="#9aa3ad" stroke-width="1.5"/>
      </g>
    </g>

    <!-- circulation pump on the return pipe -->
    <g data-b="pump" data-more="pump_running" class="tag">
      <rect x="222" y="164" width="22" height="18" rx="4" fill="#c62828" stroke="#0d1117" stroke-width="1.5"/>
      <rect x="226" y="158" width="14" height="8" rx="2" fill="#8e1c1c" stroke="#0d1117"/>
      <circle data-b="pumpLed" cx="233" cy="173" r="3" fill="#5c6b7a"/>
      <circle cx="233" cy="196" r="19" fill="#2a3340" stroke="#0d1117" stroke-width="2"/>
      <circle cx="233" cy="196" r="14" fill="#10151c"/>
      <g class="impeller" data-b="impeller">
        <g fill="#aab4c0">
          <path d="M233 196 C233 188 238 184 244 185 C242 190 238 194 233 196Z"/>
          <path d="M233 196 C240 192 246 195 247 201 C241 202 236 200 233 196Z" transform="rotate(120 233 196)"/>
          <path d="M233 196 C240 192 246 195 247 201 C241 202 236 200 233 196Z" transform="rotate(240 233 196)"/>
        </g>
        <circle cx="233" cy="196" r="3.2" fill="#dfe5ec"/>
      </g>
      <rect x="211" y="190" width="6" height="12" rx="1.5" fill="#6b717b" stroke="#0d1117"/>
      <rect x="249" y="190" width="6" height="12" rx="1.5" fill="#6b717b" stroke="#0d1117"/>
    </g>

    <!-- radiator -->
    <g data-more="indoor">
      <rect x="276" y="104" width="62" height="104" rx="6" fill="url(#radiator)" stroke="#0d1117" stroke-width="2"/>
      <rect data-b="radHeat" x="276" y="104" width="62" height="104" rx="6" fill="#f0762c" opacity="0"/>
      <g stroke="#8a939e" stroke-width="1.4">
        <line x1="288" y1="110" x2="288" y2="202"/><line x1="298" y1="110" x2="298" y2="202"/><line x1="308" y1="110" x2="308" y2="202"/>
        <line x1="318" y1="110" x2="318" y2="202"/><line x1="328" y1="110" x2="328" y2="202"/>
      </g>
      <rect x="276" y="104" width="62" height="6" rx="3" fill="#fff" opacity=".5"/>
      <circle cx="283" cy="126" r="3" fill="#7b838d"/><circle cx="283" cy="196" r="3" fill="#7b838d"/>
    </g>

    <!-- tags with the two sensors -->
    <g class="tag" data-more="flue_temperature" data-b="flueTag">
      <rect x="4" y="30" width="72" height="40" rx="8" fill="#10151c" stroke="#ff7043" stroke-width="1.6" opacity=".96"/>
      <text x="40" y="44" text-anchor="middle" font-size="8.5" font-weight="700" fill="#ff9a7a" letter-spacing=".6" data-b="flueLabel">FLUE</text>
      <text x="40" y="62" text-anchor="middle" font-size="17" font-weight="700" fill="#fff" data-b="flueText">–</text>
    </g>
    <g class="tag" data-more="water_temperature">
      <rect x="120" y="22" width="86" height="40" rx="8" fill="#10151c" stroke="#4da3ff" stroke-width="1.6" opacity=".96" data-b="jacketTagBox"/>
      <text x="163" y="36" text-anchor="middle" font-size="8.5" font-weight="700" fill="#8fc2ff" letter-spacing=".6" data-b="jacketLabel">WATER JACKET</text>
      <text x="163" y="54" text-anchor="middle" font-size="17" font-weight="700" fill="#fff" data-b="jacketText">–</text>
      <line x1="164" y1="62" x2="164" y2="92" stroke="#8fc2ff" stroke-width="1.4" stroke-dasharray="3 3"/>
    </g>
    <text data-b="pumpText" x="233" y="226" text-anchor="middle" font-size="9.5" font-weight="700" fill="#cfd6de">PUMP</text>
    <text data-b="radText" x="307" y="222" text-anchor="middle" font-size="9.5" font-weight="700" fill="#cfd6de">Radiators</text>
    <g data-more="outdoor_temperature" class="tag">
      <rect x="282" y="12" width="70" height="22" rx="11" fill="#10151c" opacity=".9"/>
      <text x="317" y="27" text-anchor="middle" font-size="11" font-weight="700" fill="#cfe6ff" data-b="outText">–</text>
    </g>
    <g data-more="climate" class="tag">
      <rect x="282" y="42" width="70" height="22" rx="11" fill="#10151c" opacity=".9"/>
      <text x="317" y="57" text-anchor="middle" font-size="11" font-weight="700" fill="#ffd9b3" data-b="inText">–</text>
    </g>
   </svg>
  </div>

  <div class="gauges" data-sec="gauges">
    <div class="g" data-more="water_temperature">
      <svg viewBox="0 0 160 120" xmlns="http://www.w3.org/2000/svg" data-b="gw">
        <g data-b="gw_bands" fill="none" stroke-width="13"></g>
        <g class="needle" data-b="gw_needle" style="transform-origin: 80px 84px">
          <path d="M80 84 L24 84" stroke="var(--primary-text-color, #222)" stroke-width="3" stroke-linecap="round"/>
        </g>
        <circle cx="80" cy="84" r="7" fill="var(--primary-text-color, #222)"/>
        <text x="80" y="114" text-anchor="middle" font-size="19" font-weight="700" fill="var(--primary-text-color, #222)" data-b="gw_text">–</text>
        <text x="12" y="100" font-size="8" fill="var(--secondary-text-color, #888)" data-b="gw_min">20</text>
        <text x="148" y="100" text-anchor="end" font-size="8" fill="var(--secondary-text-color, #888)" data-b="gw_max">80</text>
      </svg>
      <div class="gl">${s.gauge_water}</div>
    </div>
    <div class="g" data-more="flue_temperature" data-b="gf_wrap">
      <svg viewBox="0 0 160 120" xmlns="http://www.w3.org/2000/svg">
        <g data-b="gf_bands" fill="none" stroke-width="13"></g>
        <g class="needle" data-b="gf_needle" style="transform-origin: 80px 84px">
          <path d="M80 84 L24 84" stroke="var(--primary-text-color, #222)" stroke-width="3" stroke-linecap="round"/>
        </g>
        <circle cx="80" cy="84" r="7" fill="var(--primary-text-color, #222)"/>
        <text x="80" y="114" text-anchor="middle" font-size="19" font-weight="700" fill="var(--primary-text-color, #222)" data-b="gf_text">–</text>
        <text x="12" y="100" font-size="8" fill="var(--secondary-text-color, #888)">0</text>
        <text x="148" y="100" text-anchor="end" font-size="8" fill="var(--secondary-text-color, #888)" data-b="gf_max">200</text>
      </svg>
      <div class="gl">${s.gauge_flue}</div>
    </div>
  </div>

  <div class="tiles" data-sec="stats">
    <div class="tile" data-t="trend" data-more="water_trend"><div class="l">📈 ${s.trend}</div><div class="v" data-b="t_trend">–</div></div>
    <div class="tile" data-t="pump" data-more="pump_percent"><div class="l">💧 ${s.pump_now}</div><div class="v" data-b="t_pump">–</div></div>
    <div class="tile" data-t="zone" data-more="safety_zone"><div class="l">🛡️ ${s.zone}</div><div class="v" data-b="t_zone">–</div></div>
    <div class="tile" data-t="logs_eta" data-more="logs_eta"><div class="l">⏳ ${s.logs_eta}</div><div class="v" data-b="t_eta">–</div></div>
    <div class="tile" data-t="overheat" data-more="overheat_eta"><div class="l">🚨 ${s.overheat_eta}</div><div class="v" data-b="t_oh">–</div></div>
    <div class="tile" data-t="burn" data-more="burn_today"><div class="l">🔥 ${s.burn_today}</div><div class="v" data-b="t_burn">–</div></div>
    <div class="tile" data-t="pump_today" data-more="pump_today"><div class="l">⚙️ ${s.pump_today}</div><div class="v" data-b="t_pumpday">–</div></div>
    <div class="tile" data-t="max" data-more="max_water_today"><div class="l">📊 ${s.max_today}</div><div class="v" data-b="t_max">–</div></div>
    <div class="tile" data-t="starts" data-more="starts_today"><div class="l">✨ ${s.starts}</div><div class="v" data-b="t_starts">–</div></div>
    <div class="tile" data-t="logs_today" data-more="logs_today"><div class="l">🪵 ${s.logs_today}</div><div class="v" data-b="t_logs">–</div></div>
    <div class="tile" data-t="last_logs" data-more="last_logs"><div class="l">🕘 ${s.last_logs}</div><div class="v" data-b="t_lastlogs">–</div></div>
    <div class="tile" data-t="last_fire" data-more="last_fire"><div class="l">🔥 ${s.last_fire}</div><div class="v" data-b="t_lastfire">–</div></div>
    <div class="tile" data-t="chimney" data-more="chimney_hours"><div class="l">🧹 ${s.chimney}</div><div class="v" data-b="t_chimney">–</div></div>
    <div class="tile" data-t="heat" data-more="heat_power"><div class="l">♨️ ${s.heat_delivered}</div><div class="v" data-b="t_heat">–</div></div>
  </div>

  <div class="btns" data-sec="buttons">
    <button class="btn" data-press="logs_added" data-b="btn_logs">🪵 ${s.btn_logs}</button>
    <button class="btn clean" data-press="chimney_cleaned" data-b="btn_chimney">🧹 ${s.btn_chimney}</button>
  </div>
 </div>
</ha-card>`;

class StoveTpiCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._lang = null;
  }

  setConfig(config) {
    if (!config || !config.entity) throw new Error("Choose the thermostat of the Stove TPI integration (entity).");
    this._config = { show_scene: true, show_gauges: true, show_stats: true, show_buttons: true, ...config };
    this._built = false;
    if (this._hass) this._update();
  }

  set hass(hass) {
    this._hass = hass;
    this._update();
  }

  getCardSize() { return 9; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }
  static getConfigElement() { return document.createElement("stove-tpi-card-editor"); }
  static getStubConfig(hass) {
    const id = Object.keys((hass && hass.states) || {}).find(
      (e) => e.startsWith("climate.") && hass.states[e].attributes && hass.states[e].attributes.card_entities
    );
    return { entity: id || "climate.stove" };
  }

  /* ---------- helpers ---------- */
  _s() {
    const lang = ((this._hass && this._hass.language) || "en").slice(0, 2);
    return STRINGS[lang] || STRINGS.en;
  }
  _id(key) {
    if (key === "climate") return this._config.entity;
    if (key === "indoor") return this._config.entity;
    return this._map && this._map[key];
  }
  _state(key) { const id = this._id(key); return id && this._hass.states[id]; }
  _num(key) {
    const st = this._state(key);
    if (!st || st.state === "unknown" || st.state === "unavailable") return null;
    const v = parseFloat(st.state);
    return Number.isNaN(v) ? null : v;
  }
  _str(key) { const st = this._state(key); return st ? st.state : null; }
  _on(key) { const st = this._state(key); return !!st && st.state === "on"; }
  _rel(key) {
    const st = this._state(key);
    if (!st || !st.state || st.state === "unknown" || st.state === "unavailable") return "–";
    const ms = new Date(st.state).getTime();
    if (Number.isNaN(ms)) return "–";
    const sec = Math.round((ms - Date.now()) / 1000), a = Math.abs(sec);
    const rtf = new Intl.RelativeTimeFormat(this._hass.language || "en", { numeric: "auto" });
    if (a < 60) return rtf.format(0, "second");
    if (a < 3600) return rtf.format(Math.round(sec / 60), "minute");
    if (a < 86400) return rtf.format(Math.round(sec / 3600), "hour");
    return rtf.format(Math.round(sec / 86400), "day");
  }

  /* ---------- build once ---------- */
  _build() {
    const s = this._s();
    this._lang = (this._hass.language || "en").slice(0, 2);
    this.shadowRoot.innerHTML = TEMPLATE(s);
    const q = (sel) => this.shadowRoot.querySelector(sel);
    this._b = {};
    this.shadowRoot.querySelectorAll("[data-b]").forEach((el) => { this._b[el.getAttribute("data-b")] = el; });
    this._built = true;
    const root = this.shadowRoot;
    root.addEventListener("click", (ev) => {
      const press = ev.target.closest("[data-press]");
      if (press) { this._press(press); return; }
      const more = ev.target.closest("[data-more]");
      if (more) {
        const id = this._id(more.getAttribute("data-more"));
        if (id) this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId: id }, bubbles: true, composed: true }));
      }
    });
    q('[data-sec="scene"]').hidden = !this._config.show_scene;
    q('[data-sec="gauges"]').hidden = !this._config.show_gauges;
    q('[data-sec="stats"]').hidden = !this._config.show_stats;
    q('[data-sec="buttons"]').hidden = !this._config.show_buttons;
  }

  _press(btn) {
    const key = btn.getAttribute("data-press");
    const id = this._id(key);
    if (!id) return;
    if (key === "chimney_cleaned" && !window.confirm(this._s().confirm_chimney)) return;
    this._hass.callService("button", "press", { entity_id: id });
    btn.classList.add("done");
    setTimeout(() => btn.classList.remove("done"), 1200);
  }

  /* ---------- update on every state change (no re-render, so animations keep running) ---------- */
  _update() {
    if (!this._hass || !this._config) return;
    const climate = this._hass.states[this._config.entity];
    if (!climate) {
      this.shadowRoot.innerHTML = `<ha-card><div style="padding:16px">Entity not found: ${this._config.entity}</div></ha-card>`;
      this._built = false;
      return;
    }
    const lang = (this._hass.language || "en").slice(0, 2);
    if (!this._built || lang !== this._lang) this._build();
    const a = climate.attributes || {};
    this._map = a.card_entities || {};
    const set = a.card_settings || {};
    const s = this._s(), b = this._b;

    const water = this._num("water_temperature"), flue = this._num("flue_temperature");
    const hasFlue = !!set.has_flue || !!this._map.flue_temperature;
    const status = this._str("fire_status") || "unknown";
    const running = this._on("pump_running");
    const pct = this._num("pump_percent");
    const lit = ["burning", "heating_up", "add_logs", "overheating"].includes(status);

    // header
    b.title.textContent = this._config.name || a.friendly_name || s.stove;
    const cur = a.current_temperature;
    b.indoor.textContent = isNum(cur) ? `${fmt(cur)} °C` : "–";
    const tgt = a.temperature;
    b.target.textContent = isNum(tgt) ? `→ ${fmt(tgt)} °C` : "";
    const hasPreset = a.preset_mode && a.preset_mode !== "none";
    b.preset.hidden = !hasPreset;
    b.preset.textContent = hasPreset ? String(a.preset_mode) : "";
    b.mode.textContent = climate.state === "heat" ? `🔥 ${s.mode_heat}` : s.off;
    b.mode.className = "chip " + (climate.state === "heat" ? "mode-heat" : "");
    b.status.textContent = s.status[status] || status;
    b.status.className = `chip s-${status}`;

    // banners
    const crit = this._on("water_critical"), high = this._on("water_high");
    const show = (key, on, text) => { const el = b[key]; if (!el) return; el.hidden = !on; el.querySelector("span").textContent = text; };
    show("b_critical", crit, `${s.b_critical}: ${fmt(water)} °C`);
    show("b_esp", this._on("esp_safe_mode"), s.b_esp);
    show("b_sensor", this._on("water_problem"), s.b_sensor);
    show("b_high", high && !crit, `${s.b_high}: ${fmt(water)} °C`);
    show("b_flue", this._on("flue_high"), `${s.b_flue}: ${fmt(flue, 0)} °C`);
    show("b_add_logs", this._on("add_logs"), s.b_add_logs);

    // scene
    const sc = b.scene;
    sc.classList.toggle("running", running);
    const wc = waterColor(water);
    b.jw1.setAttribute("stop-color", waterColor(isNum(water) ? water + 4 : null));
    b.jw2.setAttribute("stop-color", waterColor(isNum(water) ? water - 10 : null));
    b.supply.setAttribute("stroke", isNum(water) ? waterColor(Math.max(water, 40)) : "#c0392b");
    b.radHeat.setAttribute("opacity", running && isNum(water) ? clamp((water - 30) / 60, 0, 0.5).toFixed(2) : "0");
    b.jacketText.textContent = isNum(water) ? `${fmt(water)} °C` : "–";
    b.jacketLabel.textContent = s.water_jacket;
    b.flueLabel.textContent = s.flue;
    b.flueText.textContent = isNum(flue) ? `${fmt(flue, 0)} °C` : "–";
    const flueTag = b.flueTag, flueLine = b.flueLine;
    flueTag.style.display = hasFlue ? "" : "none";
    flueLine.style.display = hasFlue ? "" : "none";
    b.flueLed.style.display = hasFlue ? "" : "none";
    b.jacketLed.setAttribute("fill", crit || high ? "#ff3b30" : "#ffcc33");
    b.jacketTagBox.setAttribute("stroke", crit ? "#ff3b30" : high ? "#ffb300" : "#4da3ff");
    b.pumpLed.setAttribute("fill", running ? "#38d66b" : "#5c6b7a");
    b.pumpText.textContent = `${s.pump} ${isNum(pct) ? fmt(pct, 0) + "%" : ""}`.trim();
    b.radText.textContent = s.radiators;
    const out = this._num("outdoor_temperature");
    b.outText.textContent = `❄ ${isNum(out) ? fmt(out) + " °C" : "–"}`;
    b.inText.textContent = `🏠 ${isNum(cur) ? fmt(cur) + " °C" : "–"}`;

    // fire: intensity from the flue (or from the status without a flue sensor)
    let level = 0;
    if (status === "burning") level = isNum(flue) ? clamp(flue / 150, 0.45, 1.15) : 0.8;
    else if (status === "heating_up") level = 0.55;
    else if (status === "add_logs") level = 0.3;
    else if (status === "overheating") level = 1.25;
    b.flames.setAttribute("opacity", level > 0 ? "1" : "0");
    b.flameScale.style.transform = `scale(${(0.35 + level * 0.65).toFixed(2)})`;
    sc.style.setProperty("--fs", `${(1.15 - Math.min(level, 1.2) * 0.45).toFixed(2)}s`);
    b.glow.setAttribute("opacity", level > 0 ? Math.min(1, 0.25 + level * 0.6).toFixed(2) : "0");
    b.embers.setAttribute("opacity", level > 0 ? "0.55" : status === "out" ? "0.06" : "0.2");
    b.floorglow.setAttribute("opacity", level > 0 ? Math.min(1, level).toFixed(2) : "0");
    b.chimney.classList.toggle("lit", lit);

    // gauges
    const lo = 20, hi = 80;
    const warn = isNum(set.warn_water) && set.warn_water > 0 ? set.warn_water : 65;
    const critical = isNum(set.crit_water) && set.crit_water > 0 ? set.crit_water : 75;
    const minw = isNum(set.min_water) ? set.min_water : 45;
    this._bands(b.gw_bands, lo, hi, [[lo, minw, "#4a90e2"], [minw, warn, "#3ec46d"], [warn, critical, "#ffc233"], [critical, hi, "#ff4d4f"]]);
    this._needle(b.gw_needle, water, lo, hi);
    b.gw_text.textContent = isNum(water) ? `${fmt(water)} °C` : "–";
    b.gw_min.textContent = lo; b.gw_max.textContent = hi;
    const fhi = 200;
    const flow = isNum(set.flue_low) ? set.flue_low : 90;
    const fhigh = isNum(set.flue_high) && set.flue_high > 0 ? set.flue_high : fhi;
    this._bands(b.gf_bands, 0, fhi, [[0, flow, "#4a90e2"], [flow, fhigh, "#3ec46d"], [fhigh, fhi, "#ff4d4f"]]);
    this._needle(b.gf_needle, flue, 0, fhi);
    b.gf_text.textContent = isNum(flue) ? `${fmt(flue, 0)} °C` : "–";
    b.gf_max.textContent = fhi;
    b.gf_wrap.hidden = !hasFlue;

    // tiles
    const tile = (name, on) => { const el = this.shadowRoot.querySelector(`[data-t="${name}"]`); if (el) el.hidden = !on; };
    const trend = this._num("water_trend");
    b.t_trend.innerHTML = isNum(trend) ? `${trend > 0 ? "+" : ""}${fmt(trend)} <small>°C/h</small>` : "–";
    b.t_pump.innerHTML = `${isNum(pct) ? fmt(pct, 0) + " %" : "–"}<small class="blk">${s.reasons[this._str("reason")] || this._str("reason") || ""}</small>`;
    b.t_zone.textContent = s.zones[this._str("safety_zone")] || this._str("safety_zone") || "–";
    const eta = this._num("logs_eta"), oh = this._num("overheat_eta");
    b.t_eta.textContent = isNum(eta) ? `${fmt(eta, 0)} ${s.min}` : "–";
    b.t_oh.textContent = isNum(oh) ? `${fmt(oh, 0)} ${s.min}` : "–";
    b.t_burn.textContent = isNum(this._num("burn_today")) ? `${fmt(this._num("burn_today"))} ${s.h}` : "–";
    b.t_pumpday.textContent = isNum(this._num("pump_today")) ? `${fmt(this._num("pump_today"))} ${s.h}` : "–";
    const mw = this._num("max_water_today"), mf = this._num("max_flue_today");
    b.t_max.innerHTML = `${fmt(mw, 0)}${hasFlue && isNum(mf) ? " / " + fmt(mf, 0) : ""} <small>°C</small>`;
    b.t_starts.textContent = isNum(this._num("starts_today")) ? fmt(this._num("starts_today"), 0) : "–";
    b.t_logs.textContent = isNum(this._num("logs_today")) ? fmt(this._num("logs_today"), 0) : "–";
    b.t_lastlogs.textContent = this._rel("last_logs");
    b.t_lastfire.textContent = this._rel("last_fire");
    b.t_chimney.textContent = isNum(this._num("chimney_hours")) ? `${fmt(this._num("chimney_hours"), 0)} ${s.h}` : "–";
    const kw = this._num("heat_power"), dt = this._num("delta_t");
    b.t_heat.innerHTML = isNum(kw) ? `${fmt(kw, 1)} <small>kW · ΔT ${fmt(dt)}</small>` : "–";
    tile("heat", !!this._map.heat_power);
    tile("logs_eta", !!this._map.logs_eta);
    tile("overheat", !!this._map.overheat_eta);
    tile("last_fire", !!this._map.last_fire);
    tile("chimney", !!this._map.chimney_hours);

    // buttons
    b.btn_logs.hidden = !this._map.logs_added;
    b.btn_chimney.hidden = !this._map.chimney_cleaned;
  }

  _bands(group, lo, hi, bands) {
    const ang = (v) => 180 - ((clamp(v, lo, hi) - lo) / (hi - lo)) * 180;
    group.innerHTML = bands
      .filter(([a, b2]) => b2 > a)
      .map(([a, b2, c]) => `<path d="${arcPath(80, 84, 62, ang(a), ang(b2))}" stroke="${c}"/>`)
      .join("");
  }
  _needle(el, v, lo, hi) {
    const frac = isNum(v) ? clamp((v - lo) / (hi - lo), 0, 1) : 0;
    el.style.transform = `rotate(${(frac * 180).toFixed(1)}deg)`;
    el.style.opacity = isNum(v) ? "1" : "0.25";
  }
}

class StoveTpiCardEditor extends HTMLElement {
  setConfig(config) { this._config = config; this._render(); }
  set hass(hass) { this._hass = hass; if (this._form) this._form.hass = hass; }
  _render() {
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.addEventListener("value-changed", (ev) => {
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: ev.detail.value }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = this._config;
    this._form.schema = [
      { name: "entity", required: true, selector: { entity: { domain: "climate", integration: "stove_tpi" } } },
      { name: "name", selector: { text: {} } },
      { type: "grid", name: "", schema: [
        { name: "show_scene", selector: { boolean: {} } },
        { name: "show_gauges", selector: { boolean: {} } },
        { name: "show_stats", selector: { boolean: {} } },
        { name: "show_buttons", selector: { boolean: {} } },
      ] },
    ];
    this._form.computeLabel = (schema) => ({
      entity: "Thermostat (Stove TPI)", name: "Name (optional)", show_scene: "Show the stove picture",
      show_gauges: "Show the gauges", show_stats: "Show the details", show_buttons: "Show the buttons",
    }[schema.name] || schema.name);
  }
}

if (!customElements.get("stove-tpi-card")) customElements.define("stove-tpi-card", StoveTpiCard);
if (!customElements.get("stove-tpi-card-editor")) customElements.define("stove-tpi-card-editor", StoveTpiCardEditor);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "stove-tpi-card")) {
  window.customCards.push({
    type: "stove-tpi-card",
    name: "Stove TPI",
    description: "Wood stove with water jacket: picture of the stove and pump, gauges, status and buttons.",
    preview: true,
    documentationURL: "https://github.com/raul811/stove_tpi",
  });
}
console.info(`%c STOVE-TPI-CARD %c ${CARD_VERSION} `, "color:#fff;background:#ef6c00;font-weight:700", "color:#ef6c00;background:#fff");
