# Agent instructions

## Repository overview

This repository contains:

- The ESPHome firmware package for a Louder-ESP32-S3 Kids Jukebox.
- The `Jukebox Tags` Home Assistant custom integration.
- Wiring diagrams and printable hardware in `hardware/`.
- Audio feedback files in `sounds/`.
- GitHub Actions validation and release workflows.

Keep changes focused. Firmware, integration, documentation, and hardware changes
can interact, so update the directly affected README and configuration as part
of the change.

## Firmware

- The factory entry point is `kids-jukebox.factory.yaml`.
- Board and shared configuration are in `kids-jukebox.yaml`.
- Jukebox-specific controls and NFC setup are in `jukebox.yaml`.
- GPIO assignments and Sonocotta package dependencies are shared upstream
  resources. Verify the Louder-ESP32-S3 Rev K2 pinout before changing pins.
- Preserve the pinned `sonocotta_ref` unless an upstream package update is
  explicitly intended.
- NFC is the generic project terminology. The integration is named
  `Jukebox Tags`; its domain is `jukebox_tags`.
- PN532 UID or tag sensor behavior must remain compatible with the integration.

ESPHome minimum version: `2026.11.0`.

## ESPHome runs

Always run ESPHome inside Docker. Do not install or invoke a host `esphome`
executable.

From the repository root, prepare local secrets and validate:

```sh
cp secrets.yaml.example secrets.yaml
docker run --rm -v "$PWD:/config" -w /config esphome/esphome:2026.11.0 \
  config kids-jukebox.factory.yaml
```

Compile with:

```sh
docker run --rm -v "$PWD:/config" -w /config esphome/esphome:2026.11.0 \
  compile kids-jukebox.factory.yaml
```

Use the Docker container for firmware updates and builds as well. Never expose
real Wi-Fi credentials or API keys in commits.

## Python environment

Python environment and dependency management is done with `uv`.

- Use `uv sync` to create or update the development environment.
- Run Python tools through `uv run`, for example `uv run yamllint --strict .`.
- Add development dependencies with `uv add --dev`, or direct dependencies with
  `uv add`.
- Keep `pyproject.toml` and `uv.lock` synchronized.
- Do not use `pip`, `pipenv`, Poetry, or Conda for repository dependency
  management.

## Home Assistant integration

The integration source is `custom_components/jukebox_tags/`.

- The manifest name and domain must remain `Jukebox Tags` and `jukebox_tags`.
- The default mapping file is `jukebox_mappings.yaml`.
- Preserve fallback support for existing `rfid_mappings.yaml` files.
- Keep `manifest.json` version aligned with integration release versions.
- Syncing upstream changes must preserve the local pause-on-removal and ESPHome
  feedback behavior. Details are in
  `custom_components/jukebox_tags/UPSTREAM.md`.

## Validation

Run the smallest relevant checks:

```sh
uv sync
uv run yamllint --strict .
```

For firmware changes, also run the Docker ESPHome `config` and `compile`
commands above. For integration or manifest changes, validate JSON and Python
syntax:

```sh
uv run python -m json.tool custom_components/jukebox_tags/manifest.json >/dev/null
uv run python -m json.tool custom_components/jukebox_tags/strings.json >/dev/null
uv run python -m json.tool custom_components/jukebox_tags/translations/en.json >/dev/null
uv run python -m compileall -q custom_components/jukebox_tags
```

GitHub Actions uses yamllint and the ESPHome build action. Do not publish
firmware-only changes as stable GitHub releases.

## Hardware

- Hardware diagrams and editable Draw.io sources are in `hardware/`.
- Speaker enclosure sources and instructions are in `hardware/speakers/`.
- The PN532 NFC reader holder is in `hardware/pn532_nfc_reader/`.
- Check physical revisions and wiring polarity before suggesting or changing
  hardware connections. Do not assume connector labels match the board revision.
