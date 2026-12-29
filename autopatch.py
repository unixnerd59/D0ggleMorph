#!/usr/bin/env python3
"""Find your own stock d0ggle.bin, verify it, and build the patched images in ./out.
usage: python autopatch.py [path/to/d0ggle.bin]
This does NOT flash anything."""
import hashlib, importlib, os, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'tools'))
SHA='93112caa267e5d79cd8bc26acfd6cda5a1a6b5a682ab7594b262dde510edba21'

def steam_dirs():
    home=Path.home()
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as k:
            yield Path(winreg.QueryValueEx(k,'SteamPath')[0])
    except (ImportError,OSError): pass
    for p in (r'C:\Program Files (x86)\Steam', home/'.steam/steam', home/'.local/share/Steam',
              home/'.var/app/com.valvesoftware.Steam/.local/share/Steam', home/'Library/Application Support/Steam'):
        yield Path(p)

def good(p): return p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==SHA

def find():
    if len(sys.argv)>1:
        p=Path(sys.argv[1])
        if not good(p): sys.exit(f'{p} is not the supported stock d0ggle.bin')
        return p
    if good(HERE/'d0ggle.bin'): return HERE/'d0ggle.bin'
    for d in steam_dirs():
        if d.is_dir():
            for p in d.rglob('d0ggle.bin'):
                if good(p): return p
    sys.exit('Supported d0ggle.bin not found. Pass its path: python autopatch.py <path>')

def build(module,boot_switch,stock):
    os.environ['BOOT_SWITCH']='1' if boot_switch else '0'
    m=importlib.import_module(module); importlib.reload(m)
    return m.patch(stock)[0]

src=find(); stock=src.read_bytes(); print('stock image:',src)
out=HERE/'out'; out.mkdir(exist_ok=True)
(out/'stock-d0ggle.bin').write_bytes(stock)
for name,mod,sw in (('steam-boot.bin','patch',False),('switch-boot.bin','patch',True),('multimode.bin','patch_ps4',True),('multimode-steam-boot.bin','patch_ps4',False)):
    img=build(mod,sw,stock); (out/name).write_bytes(img)
    print(f'{name:22} {len(img)} bytes  {hashlib.sha256(img).hexdigest()[:16]}')
print('Done. Keep stock-d0ggle.bin for restoring.')
