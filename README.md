# Kids Jukebox

An ESPHome-based jukebox for the Sonocotta Louder-ESP32-S3. A PN532 reader
scans NFC cards; Home Assistant maps each card's UID to a Music Assistant
playlist or folder. Five physical buttons control playback and volume.

The firmware is customized for this build and the `jukebox_tags` Home Assistant
integration is vendored in this repository. This project is intended as a
working personal build and a starting point for similar devices.

## Features and architecture

- ESPHome firmware for a Louder-ESP32-S3 with a TAS5805M amplifier.
- PN532 NFC reader connected over SPI. A card scan publishes its UID as the
  `Jukebox Tag` text sensor.
- Five buttons: previous, next, play/pause, volume up, and volume down.
- The Home Assistant integration maps scanned UIDs to Music Assistant
  playlists or folders and controls the selected player.
- Playback continues when a card is removed when **Pause playback when tag is
  removed** is disabled in the integration options. Scanning the same card
  again starts its mapped item again.
- Optional success and unknown-card tones are stored on the device and played
  locally through the amplifier.

Home Assistant and Music Assistant must be available for card-to-music mapping
and playback control. The ESPHome device handles NFC reading, buttons, and
local audio.

## Hardware

The reference build uses:

| Part | Reference setup |
| --- | --- |
| Controller/amplifier | Sonocotta Louder-ESP32-S3 Rev K2, TAS5805M, 8 MB flash and 8 MB PSRAM |
| NFC reader | PN532 module in SPI mode; 13.56 MHz ISO 14443A cards/tags |
| Speakers | Two 8 Ω Visaton FRS 7 full-range speakers |
| Controls | Five momentary buttons, each connected between its GPIO and GND |
| Power | 5 V supply capable of at least 3 A; the board manual specifies 5–6 V at 3 A or more, switched on the 5 V line |

The GPIO assignments in the firmware are:

| Function | GPIO |
| --- | --- |
| PN532 SPI CLK / MISO / MOSI / CS | 12 / 13 / 11 / 10 |
| Volume up / volume down | 5 / 6 |
| Play/pause | 39 |
| Previous / next | 21 / 40 |

Set the PN532 DIP switches for SPI (switch 1 OFF, switch 2 ON). The SPI pins
are on the board's Ethernet header; do not install an Ethernet module when
using this reader. The buttons use internal pull-ups and are active-low.
Speaker and power wiring details, board diagrams, and printable designs are in
[`hardware/`](./hardware/), including the
[speaker notes](./hardware/speakers/README.md) and
[PN532 holder notes](./hardware/pn532_nfc_reader/README.md).

Check the board revision and pin labels against the actual hardware before
wiring. Do not connect multiple power inputs at the same time.

The reference enclosure reuses a wooden dollhouse cabinet with two 60 x 60 mm
speaker windows in 5 mm plywood. Each speaker mounts from behind in a sealed,
printed box; the design and assembly instructions are in
[`hardware/speakers/README.md`](./hardware/speakers/README.md). The PN532 is
side-mounted so cards can be scanned without opening the cabinet; its printed
holder and mounting instructions are in
[`hardware/pn532_nfc_reader/README.md`](./hardware/pn532_nfc_reader/README.md).

For the reference power wiring, a 5 V power-bank lead feeds a latching power
switch in series with VIN: supply +5 V to the switch's common contact, connect
its normally-open contact to VIN, and connect supply GND to board GND. Connect
the switch's indicator LED to switched +5 V and GND according to the switch's
pinout. Verify polarity with a multimeter and follow the board/switch manuals.

## ESPHome firmware setup

The firmware requires ESPHome **2026.11.0 or newer**. Each device needs its
own Wi-Fi credentials and API encryption key; this repository does not publish
precompiled firmware.

1. Copy [`secrets.yaml.example`](./secrets.yaml.example) to `secrets.yaml`.
   Set your Wi-Fi name/password and the ESPHome API encryption key. If adopting
   an existing Home Assistant device, keep its existing key.
2. In [`kids-jukebox.yaml`](./kids-jukebox.yaml), set `ma_entity` to the
   Music Assistant player entity ID.
3. Validate and compile over Docker:

   ```sh
   cp secrets.yaml.example secrets.yaml
   docker run --rm -v "$PWD:/config" -w /config esphome/esphome:2026.11.0 \
     config kids-jukebox.factory.yaml
   docker run --rm -v "$PWD:/config" -w /config esphome/esphome:2026.11.0 \
     compile kids-jukebox.factory.yaml
   ```

   Run ESPHome in Docker rather than installing it on the host. Subsequent
   firmware updates can use ESPHome OTA.

The factory configuration includes the project import metadata. The
[`kids-jukebox.yaml`](./kids-jukebox.yaml) config imports functional packages
from Sonocotta's repository at a pinned commit and this repository's
device-specific [`jukebox.yaml`](./jukebox.yaml) from `main`. The RGB LED
package is omitted because GPIO21 is used by the previous button. To make
builds reproducible, pin the local package's `ref: main` to a commit hash when
testing or deploying a change; update that hash intentionally when adopting
new firmware features.

The PN532 UID is reported as text, and `Unknown` is published when a card is
removed. This allows a card to be scanned again. The integration's pause-on-
removal option defaults to the upstream behavior; disable it for this build.

## Home Assistant and Music Assistant

1. Install and configure Home Assistant and Music Assistant. Add the desired
   music provider to Music Assistant and make sure the jukebox player is
   available.
2. In HACS, add this repository as a custom repository with category
   **Integration**, install **Jukebox Tags**, and restart Home Assistant.
3. Add the **Jukebox Tags** integration. Select the `Jukebox Tag` entity
   and Music Assistant player; set the filesystem ID if your mappings use one.
4. Scan a card to fill the **Tag UID**, **Media Name**, **Alias**, and **Media
   Type** fields. Existing mappings are loaded into the fields; unmapped cards
   leave the media fields ready for a new mapping. Enter the playlist name or
   folder path and press **Save Tag Mapping**.
   Saving normalizes and writes mappings to `jukebox_mappings.yaml` in the
   Home Assistant configuration directory. Existing `rfid_mappings.yaml` files
   remain supported as a fallback, and saving for the first time creates the
   new default file.
5. In the integration options, turn off **Pause playback when tag is removed**
   to keep playback running after a scan.

To enable on-device scan sounds, set the integration's **ESPHome feedback
action** option to `esphome.kids_jukebox_tag_feedback` (replace
`kids_jukebox` with the ESPHome node name if different). Leave the option
empty to disable sounds. The success and error tones are
[`sounds/jukebox-tag-success.flac`](./sounds/jukebox-tag-success.flac) and
[`sounds/jukebox-tag-error.flac`](./sounds/jukebox-tag-error.flac).

The integration is vendored from
[XtracT/rfid_jukebox](https://github.com/XtracT/rfid_jukebox). The local
behavior changes and instructions for reviewing upstream changes are recorded
in [`UPSTREAM.md`](./custom_components/jukebox_tags/UPSTREAM.md).

## Development

### Firmware

The device-specific ESPHome package is [`jukebox.yaml`](./jukebox.yaml); the
board configuration and Sonocotta package imports are in
[`kids-jukebox.yaml`](./kids-jukebox.yaml). For a firmware change:

1. Make the smallest change in the relevant local YAML or sound file.
2. Validate with the Docker ESPHome command in [ESPHome firmware setup](#esphome-firmware-setup).
3. Build/flash to hardware where the change affects device behavior.
4. Open a pull request. GitHub Actions compiles the factory configuration on
   pushes to `main` and pull requests.

The Sonocotta package commit is selected by `sonocotta_ref` in
[`kids-jukebox.yaml`](./kids-jukebox.yaml). Review upstream changes before
bumping it. Avoid changing board pin assignments without checking for
conflicts with onboard audio, amplifier, PSRAM, and optional peripherals.

### Home Assistant integration

The integration lives in [`custom_components/jukebox_tags/`](./custom_components/jukebox_tags/).
Keep its `manifest.json` version aligned with releases:

- Patch (`0.1.3`): backward-compatible fixes.
- Minor (`0.2.0`): backward-compatible features.
- Major (`1.0.0`): incompatible changes.

When syncing upstream, compare against the recorded baseline and preserve the
local pause-on-removal and ESPHome feedback options. See
[`UPSTREAM.md`](./custom_components/jukebox_tags/UPSTREAM.md).

### CI and releases

CI checks YAML formatting and compiles the firmware; it does not distribute
device-specific firmware. Releases are manually dispatched from the Actions
tab using **Release** after the relevant change is merged to `main`. The
workflow compiles the firmware before creating a GitHub release.
The release version is applied to the ESPHome project metadata for that build;
ordinary CI builds continue to use `dev`.

There are two release streams:

- **Integration release:** use a stable SemVer version such as `0.2.0`. First
  dispatch a stable release with that version. After the firmware build
  succeeds, the workflow updates `manifest.json`, commits the change to `main`,
  and tags that commit as `v0.2.0`.
- **Firmware-only release:** use a SemVer prerelease such as
  `1.0.0-firmware.1`. It is tagged `v1.0.0-firmware.1` and published as a
  GitHub prerelease. This keeps it out of HACS's normal stable-update check.
  Firmware-only releases do not change the integration manifest version.

HACS uses the newest stable GitHub release to determine whether an integration
update is available, so firmware-only releases must remain prereleases. Users
who opt into prereleases/beta releases in HACS may still see firmware
prereleases; firmware is not installed by HACS, and users must build/flash it
with ESPHome. Do not publish firmware-only changes as stable GitHub releases.

## Upstream projects and inspiration

This project builds on the work of:

- [Sonocotta's `esp32-audio-dock`](https://github.com/sonocotta/esp32-audio-dock),
  whose Louder-ESP32-S3 hardware and ESPHome packages provide the audio-player
  foundation. Thank you for the excellent hardware and firmware work.
- [XtracT's `rfid_jukebox` (Owlbox)](https://github.com/XtracT/rfid_jukebox),
  which provided the tag-based jukebox firmware/integration starting point and
  inspiration. Thank you for making the project and hardware guidance
  available.

Please also review the upstream
[Owlbox hardware manual](https://github.com/XtracT/rfid_jukebox/blob/main/docs/manual.md)
when building or modifying the hardware.
