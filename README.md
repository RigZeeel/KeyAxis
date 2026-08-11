<div align="center">

<img src="assets/keyaxis_logo.png" width="120" alt="KeyAxis">

# KeyAxis

**Turn a cheap magnetic keyboard into real analog racing pedals.**

Press W halfway and the car creeps. Press it home and it floors.
No vendor software, no extra hardware, no browser.

[![License: MIT](https://img.shields.io/badge/License-MIT-ff5a3c.svg)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-4aa8ff)
![Status](https://img.shields.io/badge/BeamNG-confirmed%20working-3ddc84)

</div>

---

## Does this work with my keyboard?

**Only if Windows shows it as `VID 0416` / `PID 7372`.** That's the Redragon M68 /
E-YOOSO HZ-68 and the various names the same board is rebadged under.

To check: Device Manager → Keyboards → your board → Details → *Hardware Ids*.
You're looking for `HID\VID_0416&PID_7372`.

| Board | VID | PID | Status |
|-------|-----|-----|--------|
| Redragon M68 / E-YOOSO HZ-68 | `0x0416` | `0x7372` | ✅ Verified working |
| Redragon K712 RGB-M | `0x0416` | `0x7372` | ✅ Community-reported working |
| *your board here* | — | — | [contributions welcome](#adding-your-own-board) |

**The model name on the box means nothing — the USB IDs are the truth.** These
cheap magnetic boards are rebadged constantly; different brand, same IDs, almost
certainly the same protocol. If yours reports `0416:7372`, it should just work.

> ℹ️ **Non-68-key boards:** the protocol is identical, but the *on-screen* board
> is drawn as a 68-key layout. A larger board still works for pedals — you just
> won't see its extra keys in the calibration wizard. Adding a layout template is
> a small, self-contained contribution (`TEMPLATE` in `ui.html`).

Other magnetic boards (Wooting, Keychron, other controller chips) each speak
their own private protocol and **won't work as-is** — but the device layer is
pluggable, so adding one is a contained job. See below.

---

## Why this exists

Magnetic ("Hall-effect") keyboards don't just know a key is pressed — they know
**exactly how far down it is**, about 0 to 4 mm, in 40 steps. That's everything
you need for a throttle.

The board keeps that data locked inside, speaking a private language only the
vendor's web configurator understood. KeyAxis was built by wiretapping that
conversation, working out the phrasebook, and then asking the keyboard the same
question directly. It reads the raw ~1000 Hz travel stream, applies your
deadzone and curve, and feeds a **virtual Xbox controller** that any game
already knows how to talk to.

Nothing else does this for this board.

---

## Install

### The easy way
Grab **`KeyAxis-Setup.exe`** from [Releases](../../releases). It installs the
app, offers to install the ViGEmBus driver, and applies the Game Bar popup fix.
No Python needed.

### From source
```bat
python -m pip install -r requirements.txt
python app.py
```
Or just double-click **`KeyAxis.bat`**, which installs dependencies on first run.

**Requirements:** Windows 10/11 64-bit, Python 3.9+ (source only), and the
[ViGEmBus driver](https://github.com/nefarius/ViGEmBus/releases) for pedal
output. The Monitor tab works without ViGEmBus.

---

## Getting started

1. **Connect** — plug the board in, hit Connect.
2. **Calibrate once** (~1 min) — the wizard learns which physical switch each key
   is and how deep it truly goes. Saved forever, and it survives reinstalls.
3. **Bind pedals** — hit **Bind key**, then just *press the key you want*
   (or click it on the on-screen board). Pick an axis, tune deadzone and curve.
4. **Start pedals** — a virtual controller appears. Bind it in your sim like any
   wheel or pad.

The in-app **Guide** tab has diagrams, per-sim recipes and troubleshooting.

---

## The one real gotcha: trigger merge

Xbox **triggers** (RT/LT) stay independent in modern **XInput** games — but they
**collapse onto a single shared Z axis** in older **DirectInput** games. Bind two
pedals to RT and LT in an old sim and they'll fight each other.

| Game | API | Recipe |
|------|-----|--------|
| **BeamNG.drive** | XInput | Throttle → **RT**, Brake → **LT**. Works perfectly. ✅ |
| **Live for Speed** | DirectInput | Use **stick** axes — Throttle → LSY, Brake → RSY, Clutch → RSX. |
| **MX Bikes** | DirectInput | Partial. Wants **5** independent axes; an Xbox pad can't give five. 3–4 work today; full support needs the planned vJoy output mode. |

If two pedals cancel each other out, that's this. Move one to a stick axis.

---

## How it works

- Opens the keyboard's **vendor HID interface** (the enumerated entry with
  `usage_page == 0xff1b`).
- Sends an **ARM** command; the board streams event-driven frames whenever a
  key's depth changes.
- Each frame carries **row**, **col**, and **depth 0–40** → 0.0–4.0 mm.
- Depth is normalised against that key's calibrated peak, then deadzone / curve /
  invert are applied, then it's written to a virtual-gamepad axis.
- A daemon thread owns the hardware and the gamepad. The UI only polls display
  state, so input latency never depends on the interface.
- **DISARM** is always sent on stop, disconnect and exit.
- Transient USB drops (this board does that) are healed in place rather than
  dropping your connection.

The UI is an HTML page in a native pywebview window (WebView2). JS talks to
Python via `window.pywebview.api.*`. Not WebHID — Chromium blocks HID reads on
keyboards, which is precisely why the hardware layer lives in Python.

---

## The protocol is documented — take it

📄 **[PROTOCOL.md](PROTOCOL.md)** — the complete reverse-engineered wire protocol
for the `0416:7372` controller: device selection, transport framing, the ARM and
DISARM byte sequences, the travel-frame layout (with the byte offsets for both
`hidapi` and WebHID), a twenty-line working reader, and the gotchas that cost
real time.

It's deliberately implementation-agnostic — **you don't need to read any of
KeyAxis to use it.** If you're adding analog support to some other project, in
any language, start there. MIT, same as the rest of this repo. A link back is
appreciated, never required.

## Adding your own board

This is the interesting bit, and the reason it's MIT.

Every magnetic keyboard has its own arm command and frame layout, but the
*shape* is nearly always the same: arm a stream, receive `(row, col, depth)`.
The whole device definition is one `DeviceProfile` in
[`app.py`](app.py) — VID, PID, usage page, arm bytes, disarm bytes, max depth.

To add a board:

1. Find its vendor interface and capture the traffic while its own software runs
   a "travel test" or similar. A WebHID console sniffer works well if the vendor
   tool is a web app; otherwise a **Wireshark/USBPcap** capture gets you there.
2. Identify the ARM write and the frame that carries row/col/depth.
3. Add a `DeviceProfile` and append it to `SUPPORTED_PROFILES`.

[PROTOCOL.md §8](PROTOCOL.md) describes exactly how the first board was captured,
including the trick that made it possible.

**Open an issue with your capture even if you can't finish it** — a raw log is
often enough for someone else to close the loop. Equally, if a board works for
you, say so and it goes in the table above.

---

## Project layout

| File | What it is |
|------|-----------|
| `app.py` | Backend: HID reader thread, ViGEm gamepad, calibration, JS↔Python API |
| `ui.html` | The entire interface (CSS + JS inline) |
| `keysuppress.py` | Optional low-level hook to stop a pedal key typing its letter |
| `KeyAxis.spec` | PyInstaller build definition |
| `installer/KeyAxis.iss` | Inno Setup installer script |
| `fix_gamebar.bat` | Kills the `ms-gamebar` popup (reversible; `undo_gamebar.bat`) |
| `tools/assets.py` | Build-time artwork helper — not shipped, not needed to run |

User data (`calibration.json`, `settings.json`) lives next to `app.py` when
running from source, and in `%LOCALAPPDATA%\KeyAxis` once installed.

---

## FAQ

**Does the key still type its letter while it's a pedal?**
Yes, by default — and usually you want that, because games often use the same key
for other functions (BeamNG uses W for more than throttle). If you genuinely need
it silenced, switch on **suppress pedal keys** in Settings. It's a global hook, so
it's best on keys you don't type mid-race.

**A Microsoft Store popup keeps appearing.**
Windows asks for an app to open `ms-gamebar` whenever a virtual controller
appears. Run `fix_gamebar.bat` once. Fully reversible.

**"ViGEm not available."**
Install [ViGEmBus](https://github.com/nefarius/ViGEmBus/releases) and restart.

**The controller doesn't appear in my game.**
Check `joy.cpl` first. If axes move there, it's just the in-game binding. If it's
absent there, ViGEmBus isn't installed or pedals aren't started.

**Will this hurt my keyboard?**
No. KeyAxis only reads the travel stream and sends the documented arm/disarm
commands. It never writes firmware or changes stored settings.

---

## Roadmap

- **vJoy output mode** — 8 genuinely independent axes, which unlocks MX Bikes.
- More boards via the pluggable device layer.
- Draggable response-curve editor.
- Multiple simultaneous virtual controllers.

---

## License

MIT — see [`LICENSE`](LICENSE). Use it, fork it, ship it.

---

<div align="center">
<sub>Not affiliated with Redragon, E-YOOSO, illumipc, BeamNG, Live for Speed or MX Bikes.<br>
All trademarks belong to their owners.</sub>
</div>
