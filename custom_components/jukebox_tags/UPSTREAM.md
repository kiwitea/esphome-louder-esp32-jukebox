# Upstream tracking

This integration is vendored from
[XtracT/rfid_jukebox](https://github.com/XtracT/rfid_jukebox), from
the upstream integration implementation. This local copy is maintained in
`custom_components/jukebox_tags/`. The vendored baseline is commit
[`8c1759d4fdb4cc469006f5364a16f1865adce516`](https://github.com/XtracT/rfid_jukebox/commit/8c1759d4fdb4cc469006f5364a16f1865adce516).
Only the integration directory is included; the upstream firmware is not.

Local changes rename the integration to Jukebox Tags, add the `pause_on_tag_removal`
option, and provide an optional ESPHome tag feedback action. The pause option defaults to `true` to preserve upstream
behavior. Set it to `false` to leave playback running when a tag is removed.
The feedback action asks the ESPHome device to play its locally stored success
or unknown-card tone.

To review upstream changes since the vendored baseline:

```sh
git remote add rfid-jukebox-upstream https://github.com/XtracT/rfid_jukebox.git
git fetch rfid-jukebox-upstream main
git diff 8c1759d4fdb4cc469006f5364a16f1865adce516 rfid-jukebox-upstream/main -- custom_components/jukebox_tags
```

Skip the `git remote add` command if that remote is already configured.

To compare this local integration with the latest upstream version:

```sh
git diff rfid-jukebox-upstream/main -- custom_components/jukebox_tags
```

Review upstream changes before syncing them so the local option and behavior
remain intact.
