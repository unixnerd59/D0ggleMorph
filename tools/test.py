#!/usr/bin/env python3
"""Run stock and patched images in the emulator and compare behaviour."""
import random
from boot import boot
from patch_ps4 import DEVICE, CONFIG, MODE

def isr(c,ivec):
    c.x[0xC7A8]=ivec; c.call(0x0063,limit=2000000)
def control(c,bm,req,val,idx,length):
    c.x[0xC7E8:0xC7F0]=bytes([bm,req,val&255,val>>8,idx&255,idx>>8,length&255,length>>8])
    c.x[0xC7B4]=0; c.x[0xC7B5]=0; del c.xlog[:]
    isr(c,0x00)
    if (bm&0x80)==0 or (0xC7B4,0x11) in c.xlog: return None if (0xC7B4,0x11) in c.xlog else b''
    out=b''
    for _ in range(20):
        n=c.x[0xC7B5]; out+=bytes(c.x[0xC700:0xC700+n])
        if n<64 or len(out)>=length: break
        c.x[0xC7B5]=0; isr(c,0x18)
    return out
def desc(c,t,i,n): return control(c,0x80,6,t<<8|i,0,n)

def report(c,slot,st):
    # deliver st[0:16] as a radio packet, as the firmware's receive path expects
    radio=bytearray(st[:16])
    if PERM:
        for i,p in enumerate(PERM): radio[p]=st[i]
    c.iram[0x28]=18; c.iram[0x2A]=16; c.iram[0x2B]=0; c.iram[0x2C:0x3C]=radio
    del c.xlog[:]; c.call(0x3BB5,limit=20000000,R7=slot)
    ep=slot+2; return c.x[0xC7B5+2*ep], bytes(c.x[0xC700-ep*0x80:0xC700-ep*0x80+64])
PERM=None
def state(a=0,b=0,cc=0,lt=0,rt=0,x=0,y=0,rx=0,ry=0):
    s=bytearray(42); s[0],s[1],s[2],s[3],s[4]=a,b,cc,lt,rt
    for off,v in ((8,x),(10,y),(12,rx),(14,ry)): s[off:off+2]=(v&0xFFFF).to_bytes(2,'little')
    return bytes(s)

def expected(s,mem):
    a,b,c,lt,rt=s[:5]; bit=lambda v,n:(v>>n)&1
    if bit(c,3):
        if not bit(c,7): mem[:]=bytes(4)
    else: mem[:]=s[8:12]
    idle=not(bit(c,3) or bit(c,7))
    lo=[bit(b,0),bit(b,3),bit(b,2),bit(b,1),bit(b,6),bit(b,4),bit(c,6)|(bit(c,1)&idle),bit(c,2)]
    hi=[bit(a,3),bit(a,2),bit(b,5),0,bit(a,7),bit(a,5),bit(a,6),bit(a,4)]
    by=lambda l:sum(v<<i for i,v in enumerate(l))
    r=s[12:16] if bit(c,4) else bytes(4)
    return bytes([0,20,by(lo),by(hi),lt,rt])+bytes(mem)+r+bytes(6)

ok=[0]
def check(cond,what):
    assert cond,what; ok[0]+=1

stock,_=boot('../in/d0ggle.bin'); mod,_=boot('../out/d0ggle-xinput.bin')
# 1. normal mode is indistinguishable from stock
for c in (stock,mod): isr(c,0x10)
for t,i,n in [(1,0,18),(1,0,8),(2,0,9),(2,0,255),(3,0,255),(3,1,255),(3,2,255)]:
    a,b=desc(stock,t,i,n),desc(mod,t,i,n); check(a==b,('desc',t,i,n,a,b))
print('stock device  ',desc(mod,1,0,18).hex(' '))
for c in (stock,mod): control(c,0,9,1,0,0)
# learn the firmware's radio->USB byte order from the stock image
_,buf=report(stock,0,bytes(range(16))+bytes(26)); PERM=list(buf[8:24])
check(sorted(PERM)==list(range(16)),('perm',PERM)); print('radio->USB order',PERM)
report(mod,0,bytes(42))
rng=random.Random(1)
for k in range(300):
    s=bytearray(rng.randbytes(42))
    if s[1]&0x50==0x50 and s[0]&0xF0: s[0]&=~0xF0
    slot=k%4; a=report(stock,slot,bytes(s)); b=report(mod,slot,bytes(s))
    check(a==b and a[0]==64 and a[1][8:24]==bytes(s[:16]),('report',k,a,b))
print('normal mode: descriptors and 300 reports identical to stock')

# 2. the combo switches
chord=state(a=0x40,b=0x50)
del mod.xlog[:]; report(mod,0,chord)
w=[v for a,v in mod.xlog if a==0xC7D6]
check(mod.x[MODE]==1,'mode'); check(any(v&8 for v in w) and not w[-1]&8,('reconnect',w))
isr(mod,0x10)
d=desc(mod,1,0,18); check(d==DEVICE,d); print('xinput device ',d.hex(' '))
check(desc(mod,1,0,8)==DEVICE[:8],'short dev')
for n in (9,49,255): check(desc(mod,2,0,n)==CONFIG[:n],('cfg',n,desc(mod,2,0,n)))
check(control(mod,0,9,1,0,0) is not None,'set cfg')
check(mod.x[0xC7DE]&4,'EP2 IN valid'); print('inbulkval %02X in_ien %02X'%(mod.x[0xC7DE],mod.x[0xC7AC]))

# 3. reports
mem=bytearray(4)
for k in range(3000):
    a,b,c=rng.randrange(256),rng.randrange(256),rng.randrange(256)
    s=state(a,b,c,rng.randrange(256),rng.randrange(256),*[rng.randrange(-32768,32768) for _ in range(4)])
    s=bytearray(s)
    if s[1]&0x50==0x50: s[0]&=~0xF0
    s=bytes(s)
    n,buf=report(mod,0,s); e=expected(s,mem)
    check((n,buf[:20])==(20,e),('xin',k,n,buf[:20].hex(),e.hex()))
print('xinput mode: 3000 random reports match the specification')
# 4. other slots are ignored, busy endpoint is respected
before=bytes(mod.x[0xC600:0xC640]); mod.x[0xC7B9]=0; report(mod,1,state(a=0x80)); report(mod,3,state(a=0x80))
check(mod.x[0xC7B9]==0 and bytes(mod.x[0xC600:0xC640])==before,'other slot')
mod.x[0xC7B8]=2; report(mod,0,state(a=0x80)); check(mod.x[0xC7B9]==0,'busy'); mod.x[0xC7B8]=0
# 5. controller drop / bus reset send neutral
NEUTRAL=bytes([0,20])+bytes(18)
for fn,regs in ((0x2B8D,dict(R7=0)),(0x2A6E,dict(R7=0,R5=1))):
    report(mod,0,state(a=0x80,lt=200,x=30000)); mod.x[0xC7B9]=0
    mod.call(fn,**regs); got=(mod.x[0xC7B9],bytes(mod.x[0xC600:0xC614]))
    check(got==(20,NEUTRAL),(hex(fn),got))
print('other controllers ignored, busy respected, disconnect sends neutral')
# 6. power cycle returns to the normal dongle
again,_=boot('../out/d0ggle-xinput.bin'); isr(again,0x10)
check(desc(again,1,0,18)==desc(stock,1,0,18),'replug')
print('replug returns to stock identity\nPASS',ok[0],'checks')
