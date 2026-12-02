# Lucia Nude Mod 2.0

An unofficial mod for **Grand Theft Auto VI (Xbox) build 1.0.2.1 CYBERLEEK**.

> **Content warning:** this mod contains full nudity of an adult fictional
> character. Nothing else in the game is altered.

## What it does

When Lucia wears the leopard **Ribbon Tie Bikini Top** and the **Thong Bikini
Bottoms**, the garments do not render and she appears nude. Every other garment
in the game renders exactly as shipped.

| Group | Drawables | Effect |
|---|---|---|
| Bikini tops | 12 | Removed when worn |
| Bikini bottoms | 25 | Removed when worn |
| Everything else | — | Untouched |

The bikini model itself is `brabikini_fr1_002_small_ws00_full`. The
`brabikini_fr1_000` and story-top variants are included because the outfit
system can substitute them in cutscenes.

## This repository ships no game data

The package contains only **byte offsets and SHA-256 hashes**. That is why it is
a few kilobytes instead of tens of megabytes, and why it is safe to redistribute.

`lucia_patch.py` reads *your* `packs.rpf`, verifies every region against a
recorded stock hash, and zeroes the vertex and index payloads in place.

Each edit preserves the 16-byte container header, every page start offset, every
decompressed page size and every vertex/index buffer header. Only mesh payloads
are zeroed, so each drawable submits degenerate triangles and draws nothing.

## Requirements

- GTA VI on Xbox, build **1.0.2.1 (CYBERLEEK)**
- Python 3 on `PATH`

No paths are assumed. There is no default location for your game dump — the
installer asks for yours.

## Usage

Close the game first.

```
Install.bat      # apply the mod
Status.bat       # show stock / patched / unrecognised per drawable
Uninstall.bat    # restore
```

### The installer asks for one path

**Your GTA 6 game folder** — the folder that contains `packs.rpf`.

That is all it needs. You can paste either the folder or the full path to
`packs.rpf` itself; both work.

Before doing anything the script checks that the file exists and is at least
1 GiB. If a check fails it prints the reason and asks again.

The real guard is per-region: every one of the 37 regions is compared against a
recorded stock hash before it is written. Point the installer at the wrong
archive and it matches nothing, changes nothing, and reports it.

It then prints the resolved archive path and its size, and asks for confirmation
before writing anything.

```
Where is your GTA 6 game folder?
(the folder that contains packs.rpf - paste the folder, or the
 full path to packs.rpf itself)
> D:\Games\GTA6

Archive: D:\Games\GTA6\packs.rpf
Size   : 4.47 GiB
Apply the mod to this archive? [y/N]:
```

The game executable is never read or modified, and its location does not matter.

### Non-interactive

```
python lucia_patch.py install   "D:\Games\GTA6"
python lucia_patch.py uninstall "D:\Games\GTA6" --yes
python lucia_patch.py status    "D:\Games\GTA6"
```

Passing the folder skips the prompt. Add `--yes` to skip the confirmation too.

## Reversibility

Installing writes the original bytes of every modified region to
`<folder containing packs.rpf>\.LuciaBikiniBare\`. `Uninstall.bat` restores them
and verifies the result against the recorded stock hashes.

The safety model, per region:

| Region matches | Action |
|---|---|
| stock hash | patch it |
| patched hash | skip (re-running Install is a no-op) |
| neither | leave alone and report it |

That third case means the script will refuse to touch an archive it does not
recognise rather than overwrite unknown data.

## Verified

- Install from a pristine archive: 37/37 regions applied, result byte-identical
  to the tested build.
- Uninstall: 37/37 restored, archive byte-identical to the original file.

## Disclaimer

Unofficial and not affiliated with or endorsed by Rockstar Games or Take-Two
Interactive. No game assets are included or redistributed. You must own a
legitimate copy of the game. Use at your own risk.

## License

MIT for the tooling in this repository. See `LICENSE`.
