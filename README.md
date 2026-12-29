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
- Steam and Xbox 360 on PC: working on real hardware (steam-boot).
- Switch OLED: confirmed with an earlier boot-as-Switch build. The images here have not been reconfirmed on the console.
- multimode.bin: passes emulator tests only, not yet tried on hardware.
- **Possible bug:** on an earlier boot-as-Switch build, Xbox mode failed to enumerate after Switch mode. It passes in the emulator now, but is not confirmed on hardware. If Xbox fails, flash a steam-boot image and replug before switching.
- DualShock 4: PC only (no PS4 console support, no authentication). No touchpad or touchpad click; the right pad acts as the right stick. The device name still reads "Steam Controller", and calibration/info requests are answered with zeros.
- No rumble or gyro. USB suspend is disabled, so the PC may not be woken by the dongle.
- The modes imitate Microsoft, Nintendo and Sony USB identities. For personal interoperability testing.

## Reporting
Give the image name, OS or console, the chord used, what the controller light does, and any USB error.

Patch code: AGPL-3.0-or-later (see LICENSE). Mapping follows OpenPuck.
