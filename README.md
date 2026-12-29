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
- Steam and Xbox 360 on PC: working on real hardware (steam-boot).
- Switch OLED: confirmed with an earlier boot-as-Switch build. This switch-boot image has not been reconfirmed on the console.
- **Possible bug:** on an earlier switch-boot build, Xbox mode failed to enumerate after Switch mode. This source has a candidate fix, not yet confirmed on hardware. If Xbox fails, flash steam-boot.bin and replug before switching.
- PS4 mode: passes emulator tests only. No PS4 console support.
- No rumble or gyro. USB suspend is disabled, so the PC may not be woken by the dongle.
- The modes imitate Microsoft, Nintendo and Sony USB identities. For personal interoperability testing.

## Reporting
Give the image name, OS or console, the chord used, what the controller light does, and any USB error.

Patch code: AGPL-3.0-or-later (see LICENSE). Mapping follows OpenPuck.
