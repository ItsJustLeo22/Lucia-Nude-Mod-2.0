#!/usr/bin/env python3
"""Lucia Nude Mod 2.0 - reversible, ships no game data.

Makes Lucia bare when she wears the leopard "Ribbon Tie Bikini Top"
(brabikini_fr1_002) and the thong string bottoms. Everything else renders
normally.

Only mesh payload bytes are zeroed. The 16-byte container header, every page
start offset, every decompressed page size and every vertex/index buffer header
are preserved, so each drawable submits degenerate triangles and draws nothing.

Usage
-----
    python lucia_patch.py install            # asks for the GTA 6 folder
    python lucia_patch.py uninstall
    python lucia_patch.py status

    python lucia_patch.py install "D:\\Games\\GTA6"

Only the folder containing packs.rpf is needed. The game executable is never
read or modified.
"""
import hashlib
import json
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, 'manifest.json')
BACKUP = '.LuciaBikiniBare'

# packs.rpf is a fixed table of 327,680-byte slots. Anything wildly different
# is not the file we expect, so we refuse to touch it.
SLOT = 327680
MIN_SIZE = 1 << 30          # 1 GiB


def sha(b):
    return hashlib.sha256(b).hexdigest()


def looks_like_packs(path):
    try:
        st = os.stat(path)
    except OSError:
        return False, 'does not exist'
    if st.st_size < MIN_SIZE:
        return False, 'too small (%d bytes, expected > 1 GiB)' % st.st_size
    return True, 'ok'


def parse(buf):
    pages, starts, pos = [], [], 16
    while pos < len(buf) - 1:
        p = pos
        while p < len(buf) - 1 and not (buf[p] == 0x78 and buf[p + 1] in (0x01, 0x5e, 0x9c, 0xda)):
            p += 1
        if p >= len(buf) - 1:
            break
        o = zlib.decompressobj()
        try:
            d = o.decompress(buf[p:])
        except zlib.error:
            break
        if not o.eof:
            break
        u = len(buf) - p - len(o.unused_data)
        starts.append((p, u))
        pages.append(d)
        pos = p + u
    return starts, pages, pos


def descs(sysp, gl):
    u64 = lambda o: struct.unpack_from('<Q', sysp, o)[0]
    u32 = lambda o: struct.unpack_from('<I', sysp, o)[0]
    u16 = lambda o: struct.unpack_from('<H', sysp, o)[0]
    r = []
    for o in range(0, len(sysp) - 7, 8):
        v = u64(o)
        if 0x60000000 <= v < 0x60000000 + gl:
            b = o - 0x18
            if b >= 0:
                c, s = u32(b + 8), u16(b + 12)
                if 0 < c * s <= gl - (v - 0x60000000):
                    r.append((b, c, s, v - 0x60000000))
    return r


def build(buf):
    starts, pages, end = parse(buf)
    if len(pages) < 2:
        return None
    sysp = pages[0]
    gfx = b''.join(pages[1:])
    d = descs(sysp, len(gfx))
    if not d:
        return None
    g = bytearray(gfx)
    for b, c, s, begin in d:
        hdr = 128 if g[begin:begin + 4] == b'\x42\x40\x00\x00' else 10
        g[begin + min(hdr, c * s):begin + c * s] = b'\x00' * (c * s - min(hdr, c * s))
    mods = [sysp]
    gp = 0
    for pg in pages[1:]:
        mods.append(bytes(g[gp:gp + len(pg)]))
        gp += len(pg)
    out = bytearray(buf[:16])
    for i, (st, clen) in enumerate(starts):
        comp = buf[st:st + clen] if i == 0 else zlib.compress(mods[i], 9)
        if i and len(comp) > clen:
            return None
        out += comp + b'\x00' * (clen - len(comp))
        nxt = starts[i + 1][0] if i + 1 < len(starts) else end
        out += buf[st + clen:nxt]
    out += buf[end:]
    return bytes(out)


def backup_path(bdir, name):
    safe = name.replace(' ', '_').replace('/', '_').replace('\\', '_')
    return os.path.join(bdir, safe + '.bin')


def ask(prompt, default=None):
    try:
        v = input(prompt).strip().strip('"').strip("'")
    except EOFError:
        return default
    return v or default


def ask_archive():
    """Ask until we find a packs.rpf that looks right."""
    print('Where is your GTA 6 game folder?')
    print('(the folder that contains packs.rpf - paste the folder, or the')
    print(' full path to packs.rpf itself)')
    while True:
        raw = ask('> ')
        if raw is None:
            print('')
            print('No input received. Pass the folder as an argument instead:')
            print('  python lucia_patch.py install "D:\\Games\\GTA6"')
            raise SystemExit(2)
        if not raw:
            print('  A path is required.')
            continue
        cand = raw if os.path.basename(raw).lower() == 'packs.rpf' \
            else os.path.join(raw, 'packs.rpf')
        cand = os.path.abspath(cand)
        ok, why = looks_like_packs(cand)
        if ok:
            return cand
        print('  Not usable: %s (%s)' % (cand, why))
        if why == 'does not exist':
            print('  Check the folder path and try again.')


def main():
    args = list(sys.argv[1:])
    if not args:
        print('usage: lucia_patch.py install|uninstall|status [game_folder] [--yes]')
        return 2
    cmd = args.pop(0).lower()
    if cmd not in ('install', 'uninstall', 'status'):
        print('unknown command:', cmd)
        return 2

    assume_yes = False
    positional = []
    for a in args:
        if a in ('--yes', '-y'):
            assume_yes = True
        else:
            positional.append(a)

    game_dir = positional[0] if positional else None

    if game_dir:
        cand = game_dir if os.path.basename(game_dir).lower() == 'packs.rpf' \
            else os.path.join(game_dir, 'packs.rpf')
        archive = os.path.abspath(cand)
        ok, why = looks_like_packs(archive)
        if not ok:
            print('packs.rpf not usable at %s (%s)' % (archive, why))
            return 2
    else:
        archive = ask_archive()

    print()
    print('Archive:', archive)
    print('Size   :', '%.2f GiB' % (os.path.getsize(archive) / (1 << 30)))

    man = json.load(open(MANIFEST))
    if not assume_yes and cmd != 'status':
        verb = 'Apply the mod to' if cmd == 'install' else 'Restore the original bytes in'
        ans = ask('%s this archive? [y/N]: ' % verb, 'n').lower()
        if ans not in ('y', 'yes'):
            print('Cancelled. Nothing was changed.')
            return 1

    bdir = os.path.join(os.path.dirname(archive), BACKUP)
    done = skipped = unknown = 0
    # status only reads; never request write access for it
    mode = 'rb' if cmd == 'status' else 'r+b'
    try:
        f = open(archive, mode)
    except PermissionError:
        print()
        print('Cannot open packs.rpf - it is in use by another program.')
        print('Close the game (and any launcher holding the file), then run again.')
        return 2
    with f:
        for t in man['targets']:
            f.seek(t['offset'])
            cur = f.read(t['length'])
            if len(cur) != t['length']:
                print('  short read:', t['name'])
                unknown += 1
                continue
            h = sha(cur)
            if cmd == 'install':
                if h == t['patched_sha256']:
                    skipped += 1
                    continue
                if h != t['stock_sha256']:
                    print('  unrecognised bytes, left alone:', t['name'])
                    unknown += 1
                    continue
                new = build(cur)
                if new is None or len(new) != len(cur):
                    print('  could not patch:', t['name'])
                    unknown += 1
                    continue
                sa, pa, _ = parse(new)
                sb, pb, _ = parse(cur)
                if [x[0] for x in sa] != [x[0] for x in sb] or \
                   [len(x) for x in pa] != [len(x) for x in pb]:
                    print('  layout mismatch, left alone:', t['name'])
                    unknown += 1
                    continue
                os.makedirs(bdir, exist_ok=True)
                with open(backup_path(bdir, t['name']), 'wb') as o:
                    o.write(cur)
                f.seek(t['offset'])
                f.write(new)
                f.flush()
                done += 1
            elif cmd == 'uninstall':
                bp = backup_path(bdir, t['name'])
                if not os.path.isfile(bp):
                    skipped += 1
                    continue
                orig = open(bp, 'rb').read()
                if sha(orig) != t['stock_sha256']:
                    print('  backup is not pristine, left alone:', t['name'])
                    unknown += 1
                    continue
                f.seek(t['offset'])
                f.write(orig)
                f.flush()
                done += 1
            else:
                state = ('patched  ' if h == t['patched_sha256'] else
                         'stock    ' if h == t['stock_sha256'] else 'unknown  ')
                print('  ' + state + t['name'])
    if cmd == 'status':
        return 0
    print()
    print('%s: %d applied, %d already in place, %d skipped/unknown'
          % (cmd, done, skipped, unknown))
    return 0 if unknown == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
