# Hardware

Reference hardware, wiring, and enclosure assets for the Kids Jukebox.

## Louder-ESP32-S3 Rev K2 pinout

![Louder-ESP32-S3 Rev K2 pinout](louder-esp32-rev-k2-pinout.drawio.png)

The editable source is [`louder-esp32-rev-k2-pinout.drawio`](louder-esp32-rev-k2-pinout.drawio).

## Full jukebox wiring diagram

![Full jukebox wiring diagram](kids-jukebox-wiring.png)

The editable source is [`kids-jukebox-wiring.drawio`](kids-jukebox-wiring.drawio).

## Construction notes

- [`speakers/`](speakers/README.md): printed speaker enclosures for the two 8 Ω Visaton FRS 7 drivers.
- [`pn532_nfc_reader/`](pn532_nfc_reader/README.md): PN532 NFC reader holder, mounting dimensions, and assembly notes.

Before wiring, verify the board revision, connector labels, switch pinout, and supply polarity against the physical parts. The reference build uses a 5 V supply rated for at least 3 A and switches the 5 V supply to VIN. Do not connect multiple power inputs at the same time.
