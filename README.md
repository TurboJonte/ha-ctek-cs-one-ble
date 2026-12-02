# CTEK CS ONE for Home Assistant

Unofficial Home Assistant integration for the **CTEK CS ONE (Gen 1, Bluetooth)** 12 V battery charger.
It talks to the charger locally over Bluetooth LE: no cloud, no CTEK app needed once paired.

> Not affiliated with or endorsed by CTEK. Use at your own risk.

## Features

- Battery voltage, charging current and charging power
- Charge state (idle, check, bulk, absorption, float, maintenance, supply, …)
- Active charge program (e.g. `APTO`)
- Remaining time, internal temperature, LED brightness, error code
- Charge time (h) and charge delivered (Ah) for the current session
- Lifetime charge time (h) and lifetime charge delivered (Ah)
- Charge step (internal step of the charge curve, see below)
- Live updates: charge state, program and remaining time are pushed by the charger; other values are polled every 30 s
- Diagnostics download with a raw dump of every characteristic (helps decode the remaining values)
- Optional "Wake up battery" button (same as the app's WAKE UP), disabled by default

Some values are exposed as `(raw)` diagnostic sensors because their meaning/units are not confirmed yet
(ambient temperature, detected battery type, estimated capacity).
Contributions with verified decodings are very welcome.

## Requirements

- Home Assistant 2024.10 or newer with the Bluetooth integration
- A **connectable** Bluetooth adapter or an ESPHome Bluetooth proxy within range of the charger.
  Passive-only scanners (e.g. Shelly devices) cannot connect.
- If you use a local adapter and the charger is not found as connectable, set the adapter's scanning
  mode to **active** (Settings → Devices & services → Bluetooth → adapter → Configure).

## Installation

### HACS (custom repository)

1. HACS → ⋮ → *Custom repositories* → add this repository's URL, category **Integration**.
2. Install **CTEK CS ONE** and restart Home Assistant.

### Manual

Copy `custom_components/ctek_cs_one` into your Home Assistant `config/custom_components/` folder and restart.

## Setup and pairing

The charger only exposes its data over an encrypted (bonded) connection, and it only accepts pairing:

- with **no battery connected**, and
- during the **first 2 minutes after it is plugged into mains** (blue LEDs blinking).

Steps:

1. Close the CTEK app on your phone (the charger accepts one connection at a time).
2. Add the integration (it is usually discovered automatically as `CS_ONE_xxxxxx`).
3. Disconnect the battery, unplug the charger from mains for ~10 s and plug it back in.
4. Wait for the next update (≤ 30 s). The integration pairs automatically; the bond is stored by BlueZ,
   so this is only needed once.
5. Reconnect the battery.

If the charger is reset or stops responding after a firmware update, repeat steps 3–5.

## Protocol notes

All integers are little-endian.

| Service | Characteristic | Meaning | Encoding |
|---|---|---|---|
| `c6110001-756e-425d-9ab4-76e46e4adc17` | `…0003` | Battery voltage | uint16, mV |
| | `…0004` | Charging current | uint16, mA |
| | `…0005` | State of charge | uint8, % (reads 0 during absorption) |
| | `…0007` | Charge state | uint8, see below |
| | `…0008` | Detected battery type | uint8 (unknown mapping) |
| | `…0009` | Estimated capacity | uint16 (unit unknown, not Ah) |
| | `…000a` | Ambient temperature | uint8 (unverified) |
| | `…000b` | Remaining time | uint8, hours, 255 = unknown |
| | `…000c` | Charge time, this session | uint16, whole hours |
| | `…000d` | Charge delivered, this session | uint16, whole Ah |
| | `…000e` | Error code | uint32 |
| | `…000f` | Lifetime charge time | uint32, whole hours |
| | `…0010` | Lifetime charge delivered | uint32, whole Ah |
| | `…0011` | Internal temperature | sint8, °C |
| | `…0012` | Charge step | uint16, see below |
| | `…0002` | Stored program entry | uint16 id + zero-padded name |
| | `…0014` | Session record (notify) | 36 bytes, not decoded yet |
| `c6110001-756e-425d-9ab4-76e46e4adcb1` | `…0002` | Active program id | uint16, read/write/notify |
| | `…0006` | Wake-up button | write uint8 `1` |
| `a77d0001-baf5-4349-967e-c617093fa66f` | `a77d0002-…` | LED brightness | uint8, % |

Charge states: 0 error, 1 idle, 2 waiting, 3 start, 4 check, 5 charge, 6 care (maintenance),
7 bulk, 8 absorption, 9 float, 10 pulse, 11 analyze, 12 wake up, 13 supply, 14 stopped.

Charge step values observed so far (program APTO, 74 Ah lead-acid starter battery):

| Step | Charge state | Behaviour |
|---|---|---|
| 1 (`0x01`) | idle | no battery connected |
| 21 (`0x15`) | absorption | constant voltage ~14.3 V |
| 22 (`0x16`) | maintenance | rest, no current |
| 23 (`0x17`) | maintenance | voltage held at ~13.5 V |

The session and lifetime counters were verified by integrating the measured current
over a 9 hour night: each Ah step matched ~1.0 Ah delivered, each hour step ~60 min.

## License

MIT
