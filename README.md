# Steam Controller (2015) dongle: multi-mode patch

**Experimental. Flashing can brick your dongle. Recovery from an image that does not boot is unverified.**
Contains no Valve firmware. Build from your own stock `d0ggle.bin`. Do not share patched `.bin` files.

## Build
Needs Python 3. Run `autopatch.bat` (Windows) or `python3 autopatch.py`. Images appear in `out/`.
No flasher is included.

## Images

| File | Powers up as | Modes |
|---|---|---|
| **multimode.bin** | Switch Pro Controller | Switch Pro, DualShock 4, Xbox 360, Steam |
| multimode-steam-boot.bin | Steam dongle | same four |
| switch-boot.bin | Switch Pro Controller | Switch Pro, Steam, Xbox 360 |
| steam-boot.bin | Steam dongle | Steam, Xbox 360, Switch Pro |

## Chords (hold Start + Back, then)
A = Switch, B = DualShock 4 (multimode images only), X = Xbox 360, Y = Steam.
Replugging returns to the image's power-up mode.

## Status
- **PC:** Steam, Xbox 360, and DualShock 4 modes are confirmed working on real hardware (including switching to Xbox 360 mode from boot-as-Switch builds).
- **Nintendo Switch OLED:** Confirmed working with boot-as-Switch builds (`multimode.bin` / `switch-boot.bin`).
- **Xbox 360 console:** Should work, though not yet verified on real hardware.
- **PS4 console:** Not supported (PC only, no console authentication).
- **DualShock 4 details:** No touchpad or touchpad click; the right pad acts as the right stick. The device name still reads "Steam Controller", and calibration/info requests are answered with zeros.
- No rumble or gyro. USB suspend is disabled, so the PC may not be woken by the dongle.
- The modes imitate Microsoft, Nintendo and Sony USB identities. For personal interoperability testing.

## Reporting
Give the image name, OS or console, the chord used, what the controller light does, and any USB error.

Patch code: AGPL-3.0-or-later (see LICENSE). Mapping follows OpenPuck.
