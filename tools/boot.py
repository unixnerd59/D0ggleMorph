from emu import CPU
def ready(c): c.sfr[0xC0]|=1
def boot(path,steps=4000000):
    c=CPU(open(path,'rb').read())
    for a in range(len(c.code)-2):
        if c.code[a:a+3]==b"\x30\xc0\xfd": c.hooks[a]=ready
    seen=set()
    for i in range(steps):
        h=c.hooks.get(c.pc)
        if h: h(c)
        seen.add(c.pc); c.step()
    return c,seen
if __name__=='__main__':
    c,seen=boot('../in/d0ggle.bin')
    print('pc %04X'%c.pc,'main loop',0x2247 in seen,'usb init',0x300c in seen,'IE %02X'%c.sfr[0xA8])
