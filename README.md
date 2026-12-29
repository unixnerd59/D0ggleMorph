# Steam Controller (2015) dongle: multi-mode patch

**Experimental. Flashing can brick your dongle. Recovery from an image that does not boot is unverified.**
Contains no Valve firmware. Build from your own stock `d0ggle.bin`. Do not share patched `.bin` files.

## Build
Needs Python 3. Run `autopatch.bat` (Windows) or `python3 autopatch.py`. Images appear in `out/`.
No flasher is included.

## Images

| File | Powers up as | Modes |
|---|---|---|
| steam-boot.bin | Steam dongle | Steam, Xbox 360, Switch Pro |
| switch-boot.bin | Switch Pro Controller | Switch Pro, Steam, Xbox 360 |
| ps4-experimental.bin | Steam dongle | adds DualShock 4 (PC only) |

## Chords (hold Start + Back, then)
X = Xbox 360, A = Switch, Y = Steam, B = PS4 (ps4 image only).

## Status
- **PC:** Steam, Xbox 360, and PS4 modes are confirmed working on real hardware (including switching to Xbox 360 mode from `switch-boot.bin`).
- **Nintendo Switch OLED:** Confirmed working with `switch-boot.bin`.
- **Xbox 360 console:** Should work, though not yet verified on real hardware.
- **PS4 console:** Not supported (PC only).
- No rumble or gyro. USB suspend is disabled, so the PC may not be woken by the dongle.
- The modes imitate Microsoft, Nintendo and Sony USB identities. For personal interoperability testing.

## Reporting
Give the image name, OS or console, the chord used, what the controller light does, and any USB error.

Patch code: AGPL-3.0-or-later (see LICENSE). Mapping follows OpenPuck.
