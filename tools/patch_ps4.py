#!/usr/bin/env python3
"""Build an XInput-capable image from a stock d0ggle.bin.
usage: patch.py d0ggle.bin out.bin
Contains no Valve code: it only rewrites six 3-byte sites and appends new code."""
import sys, hashlib

STOCK_SHA='93112caa267e5d79cd8bc26acfd6cda5a1a6b5a682ab7594b262dde510edba21'
BASE=0x4B00
KEY=0x8701
MODE=0x8700      # 0 = stock dongle, n = XInput for slot n-1
TYPE=0x8702      # 0 = Xbox 360, 1 = Switch (HORIPAD)
MEM=0x8720       # remembered left stick, 4 bytes
TMP=0x8710       # copy of 16 state bytes
EPBUF,EPCS,EPBC=0xC600,0xC7B8,0xC7B9          # EP2 IN (Xbox)
SBUF,SCS,SBC=0xC680,0xC7B6,0xC7B7             # EP1 IN (Switch)

class Asm:
    def __init__(s,org): s.org=org; s.b=bytearray(); s.lab={}; s.fix=[]
    def pc(s): return s.org+len(s.b)
    def L(s,n): assert n not in s.lab; s.lab[n]=s.pc()
    def e(s,*x): s.b.extend(x)
    def rel(s,n): s.fix.append(('rel',len(s.b),n)); s.e(0)
    def abs(s,op,n): s.e(op); s.fix.append(('abs',len(s.b),n)); s.e(0,0)
    def done(s):
        for k,i,n in s.fix:
            t=s.lab[n] if isinstance(n,str) else n
            if k=='abs': s.b[i]=t>>8; s.b[i+1]=t&255
            else:
                o=t-(s.org+i+1); assert -128<=o<128,n; s.b[i]=o&255
        return bytes(s.b)
    # instructions used below
    def dptr(s,v): s.e(0x90,v>>8,v&255)
    def movx_r(s): s.e(0xE0)
    def movx_w(s): s.e(0xF0)
    def inc_dptr(s): s.e(0xA3)
    def mov_a(s,v): s.e(0x74,v)
    def clr_a(s): s.e(0xE4)
    def a_rn(s,n): s.e(0xE8+n)
    def rn_a(s,n): s.e(0xF8+n)
    def rn_imm(s,n,v): s.e(0x78+n,v)
    def a_d(s,d): s.e(0xE5,d)
    def d_a(s,d): s.e(0xF5,d)
    def d_rn(s,d,n): s.e(0x88+n,d)
    def d_imm(s,d,v): s.e(0x75,d,v)
    def mov_c(s,bit): s.e(0xA2,bit)
    def mov_bit_c(s,bit): s.e(0x92,bit)
    def orl_c(s,bit): s.e(0x72,bit)
    def orl_c_not(s,bit): s.e(0xA0,bit)
    def anl_c(s,bit): s.e(0x82,bit)
    def anl_c_not(s,bit): s.e(0xB0,bit)
    def jz(s,n): s.e(0x60); s.rel(n)
    def jnz(s,n): s.e(0x70); s.rel(n)
    def jc(s,n): s.e(0x40); s.rel(n)
    def jnc(s,n): s.e(0x50); s.rel(n)
    def jb(s,b,n): s.e(0x20,b); s.rel(n)
    def jnb(s,b,n): s.e(0x30,b); s.rel(n)
    def djnz(s,r,n): s.e(0xD8+r); s.rel(n)
    def sjmp(s,n): s.e(0x80); s.rel(n)
    def ljmp(s,n): s.abs(0x02,n)
    def lcall(s,n): s.abs(0x12,n)
    def ret(s): s.e(0x22)

A=0xE0; Bn=0xF0; DPL=0x82; DPH=0x83
def bit(byte,n): return byte+n            # bit address inside ACC or B

DEVICE=bytes([18,1,0,2,0xFF,0xFF,0xFF,64, 0x5E,0x04,0x8E,0x02,0x14,0x01,1,2,0,1])
CONFIG=bytes([9,2,49,0,1,1,0,0xA0,250,
              9,4,0,0,2,0xFF,0x5D,0x01,0,
              17,0x21,0,1,1,0x25,0x82,0x14,0,0,0,0,0x13,0x01,0x08,0,0,
              7,5,0x82,3,32,0,4,
              7,5,0x01,3,32,0,8])
assert len(CONFIG)==49

PDEVICE=bytes([18,1,0,2,0,0,0,64, 0x4C,0x05,0xC4,0x05,0x00,0x01,1,2,0,1])   # DualShock 4
PRPT=bytes.fromhex('05010905a101850109300931093209351500 26ff00 750895048102 09391500250775049501 8142 05091901290e15002501 7501950e8102 750695018101'
    ' 050109330934 150026ff00 750895028102 0600ff0920 95368102 c0'.replace(' ',''))
PCONFIG=bytes([9,2,34,0,1,1,0,0x80,250, 9,4,0,0,1,3,0,0,0,
               9,0x21,0x11,1,0,1,0x22,len(PRPT),0, 7,5,0x82,3,64,0,4])
assert len(PCONFIG)==34 and len(PRPT)<256
SDEVICE=bytes([18,1,0,2,0,0,0,64, 0x7E,0x05,0x09,0x20,0x20,0x02,1,2,0,1])   # Pro Controller
RPT=bytes.fromhex(
 '050115000904a1018530050105091901290a150025017501950a5500650081020509190b290e150025017501950481027501950281030b01000100a100'
 '0b300001000b310001000b320001000b35000100150027ffff0000751095048102c00b39000100150025073500463b0165147504950181420509190f29'
 '12150025017501950481027508953481030600ff852109017508953f8103858109027508953f8103850109037508953f9183851009047508953f918385'
 '8009057508953f9183858209067508953f9183c0')
SCONFIG=bytes([9,2,41,0,1,1,0,0xA0,250, 9,4,0,0,2,3,0,0,0,
               9,0x21,0x11,1,0,1,0x22,len(RPT),0, 7,5,0x01,3,64,0,8, 7,5,0x82,3,64,0,8])
assert len(SCONFIG)==41 and len(RPT)<256

MAC=bytes([0x7C,0xBB,0x8A,0x00,0x00,0x10])
R81=bytes([1,0,3])+MAC
DEVINFO=bytes([3,0x48,3,2])+MAC+bytes([1,1])
PAIR1=bytes([1])+MAC+bytes([0,0x25,8])+b'Pro Controller'+bytes(5)+bytes([0x68])
PAIR2=bytes.fromhex('02e5c8e49205ffc98a7dea15f619ba8213')+bytes(14)
PAIR3=bytes([3])+bytes(30)
TRIG=bytes([0,0xCC,0,0xEE,0,0xFF])
assert len(PAIR1)==30 and len(PAIR2)==31
def pack12(v):
    o=[]
    for i in range(0,6,2): o+=[v[i]&255,((v[i+1]&15)<<4)|(v[i]>>8),v[i+1]>>4]
    return bytes(o)
def spi_table():
    t=bytearray(b'\xff'*176)
    R,C=1800,2048
    for off,d in ((0x20,bytes.fromhex('000000000000004000400040000000000000' '3b343b343b34')),
                  (0x3D,pack12([R,R,C,C,R,R])+pack12([C,C,R,R,R,R])),
                  (0x50,bytes.fromhex('323232e6e6e6323232323232ff')),
                  (0x80,bytes.fromhex('50fd0000c60f0f30619630f3d414544115 54c7799c333663'.replace(' ',''))),
                  (0x98,bytes.fromhex('0f30619630f3d41454411554c7799c333663'))):
        t[off:off+len(d)]=d
    return bytes(t)

import os
BOOT_SWITCH=os.environ.get('BOOT_SWITCH','1')=='1'   # power up as the Switch pad
def usbstr(t): return bytes([2+2*len(t),3])+t.encode('utf-16le')
SMAKER,SPRODUCT=usbstr('Nintendo Co., Ltd.'),usbstr('Pro Controller')

PEND,CID,CARG,TIMER,RMODE,STREAM=0x8703,0x8704,0x8705,0x870C,0x870D,0x870E
OUT=0xC640                                  # endpoint 1 OUT buffer (0xC6C0 is endpoint 0)
def switch_code(a):
    def wr(adr,v): a.dptr(adr); a.mov_a(v); a.movx_w()
    def rd(adr): a.dptr(adr); a.movx_r()
    def cp(src,dst,x): rd(src); a.dptr(dst); a.movx_w()
    def copyc(label,dstlo,n):
        a.abs(0x90,label); a.e(0xAA,DPL,0xAB,DPH)      # R2=lo R3=hi
        a.rn_imm(5,dstlo); a.rn_imm(4,n); a.lcall('copyc')

    # SETUP interrupt: run the stock handler, then arm our OUT endpoint after SET_CONFIGURATION
    a.L('sud_stock'); a.dptr(0xC7AB); a.ljmp(0x34B0)
    a.L('sud')
    a.lcall('getmode'); a.jz('sud_stock')
    a.lcall('is_sw'); a.jz('sud_stock')
    wr(0xC7AB,1); a.lcall(0x30C5)
    rd(0xC7E8); a.jnz('sud_end')
    rd(0xC7E9); a.e(0xB4,9); a.rel('sud_end')
    for adr in (0xC7AD,0xC7DF): rd(adr); a.e(0x44,0x02); a.movx_w()
    wr(0xC7C7,0xFF)
    for v in (PEND,RMODE,STREAM): wr(v,0)
    a.L('sud_end'); a.ljmp(0x361D)

    # IN-complete interrupt
    a.L('in_stock'); a.dptr(0xC7A8); a.ljmp(0x3508)
    a.L('inirq')
    rd(0xC7A8); a.e(0xB4,0x28); a.rel('in_stock')
    a.lcall('getmode'); a.jz('in_stock')
    a.lcall('is_sw'); a.jz('in_stock')
    wr(0xC7A9,0x04); a.lcall('pump'); a.ljmp(0x361D)

    # OUT interrupt: endpoint 1 carries the Switch's commands
    a.L('out_stock'); a.dptr(0xC7A8); a.ljmp(0x3587)
    a.L('outirq')
    rd(0xC7A8); a.e(0xB4,0x24); a.rel('out_stock')
    a.lcall('getmode'); a.jz('out_stock')
    a.lcall('is_sw'); a.jz('out_stock')
    wr(0xC7AA,0x02)
    rd(OUT); a.e(0xB4,0x80); a.rel('not80')
    rd(OUT+1); a.jz('out_done'); a.e(0xC3,0x94,4); a.jnc('out_done')     # only 1..3 get a reply
    cp(OUT+1,CARG,0); wr(CID,0x80); wr(PEND,1); a.sjmp('out_done')
    a.L('not80'); a.e(0xB4,0x01); a.rel('out_done')                    # A still holds the id
    for i,o in enumerate((10,11,12,13,14,15)): cp(OUT+o,CARG+i,0)      # subcommand, 5 args
    wr(CID,0x01); wr(PEND,1)
    a.L('out_done'); wr(0xC7C7,0xFF); a.lcall('pump'); a.ljmp(0x361D)

    # send whatever is waiting, if the IN buffer is free (interrupts must be off)
    a.L('pump')
    rd(0xC7B8); a.jb(0xE1,'p_ret')
    rd(PEND); a.jnz('p_reply')
    rd(STREAM); a.jz('p_ret')
    rd(RMODE); a.e(0xB4,0x30); a.rel('p_ret')
    a.clr_a(); a.dptr(STREAM); a.movx_w()
    a.lcall('zero'); wr(EPBUF,0x30); a.lcall('prefix'); a.sjmp('p_send')
    a.L('p_ret'); a.ret()
    a.L('p_reply')
    wr(PEND,0); a.lcall('zero')
    rd(CID); a.e(0xB4,0x80); a.rel('p_sub')
    wr(EPBUF,0x81)
    rd(CARG); a.e(0xB4,1); a.rel('p_81')
    copyc('r81',1,len(R81)); a.sjmp('p_send')
    a.L('p_81'); a.dptr(EPBUF+1); a.movx_w(); a.sjmp('p_send')
    a.L('p_send'); wr(EPBC,64); a.ret()
    a.L('p_sub')
    wr(EPBUF,0x21); a.lcall('prefix')
    cp(CARG,EPBUF+14,0)
    rd(CARG)
    for val,lab in ((0x01,'s01'),(0x02,'s02'),(0x10,'s10'),(0x03,'s03'),(0x04,'s04'),(0x21,'s21')):
        a.e(0xB4,val,3); a.ljmp(lab)                   # CJNE A,#val,+3 ; LJMP
    wr(EPBUF+13,0x80); a.ljmp('p_send')
    a.L('s21'); wr(EPBUF+13,0xA0); a.ljmp('p_send')
    a.L('s02'); wr(EPBUF+13,0x82); copyc('devinfo',15,len(DEVINFO)); a.ljmp('p_send')
    a.L('s04'); wr(EPBUF+13,0x83); copyc('trig',15,len(TRIG)); a.ljmp('p_send')
    a.L('s03'); wr(EPBUF+13,0x80)
    rd(CARG+1); a.e(0xB4,0x30,4); a.dptr(RMODE); a.movx_w(); a.ljmp('p_send')
    a.L('s01'); wr(EPBUF+13,0x81)
    rd(CARG+1); a.e(0xB4,1); a.rel('s01_b')
    copyc('pair1',15,len(PAIR1)); a.ljmp('p_send')
    a.L('s01_b'); a.e(0xB4,2); a.rel('s01_c')
    copyc('pair2',15,len(PAIR2)); a.ljmp('p_send')
    a.L('s01_c'); copyc('pair3',15,len(PAIR3)); a.ljmp('p_send')

    # SPI flash read: echo address and length, then bytes from the table (0x6000..0x60AF), else FF
    a.L('s10'); wr(EPBUF+13,0x90)
    for i in range(4): cp(CARG+1+i,EPBUF+15+i,0)
    rd(CARG+5); a.e(0xC3,0x94,0x1E); a.jc('len_ok')
    a.mov_a(0x1D); a.sjmp('len_set')
    a.L('len_ok'); rd(CARG+5)
    a.L('len_set'); a.dptr(EPBUF+19); a.movx_w()
    a.jnz('len_nz'); a.ljmp('p_send')
    a.L('len_nz'); a.rn_a(4); a.rn_imm(6,0)
    a.L('spi_l')
    rd(CARG+2); a.e(0xB4,0x60); a.rel('spi_ff')
    rd(CARG+3); a.jnz('spi_ff')
    rd(CARG+4); a.jnz('spi_ff')
    rd(CARG+1); a.e(0x2E); a.jc('spi_ff')              # ADD A,R6
    a.rn_a(5); a.e(0xC3,0x94,176); a.jnc('spi_ff')
    a.abs(0x90,'spi'); a.a_rn(5); a.e(0x93); a.sjmp('spi_put')
    a.L('spi_ff'); a.mov_a(0xFF)
    a.L('spi_put'); a.d_a(Bn); a.a_rn(6); a.e(0x24,20); a.d_a(DPL); a.d_imm(DPH,EPBUF>>8); a.a_d(Bn); a.movx_w()
    a.e(0x0E); a.djnz(4,'spi_l'); a.ljmp('p_send')

    a.L('zero')
    a.dptr(EPBUF); a.clr_a(); a.rn_imm(7,64)
    a.L('z_l'); a.movx_w(); a.inc_dptr(); a.djnz(7,'z_l'); a.ret()

    a.L('copyc')                                    # R3:R2 code source, R5 offset in EPBUF, R4 count
    a.rn_imm(6,0)
    a.L('cc_l'); a.d_rn(DPH,3); a.d_rn(DPL,2); a.a_rn(6); a.e(0x93); a.d_a(Bn)
    a.a_rn(6); a.e(0x2D); a.d_a(DPL); a.d_imm(DPH,EPBUF>>8); a.a_d(Bn); a.movx_w()
    a.e(0x0E); a.djnz(4,'cc_l'); a.ret()

    # bytes 1..12 of reports 0x21 and 0x30: timer, battery, buttons, both sticks
    a.L('prefix')
    rd(TIMER); a.e(0x04); a.movx_w(); a.dptr(EPBUF+1); a.movx_w()
    wr(EPBUF+2,0x80); wr(EPBUF+12,0x09)
    a.d_imm(Bn,0); rd(TMP)
    for src,dst in ((6,0),(4,1),(7,2),(5,3),(2,6),(0,7)):
        a.mov_c(bit(A,src)); a.mov_bit_c(bit(Bn,dst))
    a.dptr(EPBUF+3); a.a_d(Bn); a.movx_w()
    a.d_imm(Bn,0); rd(TMP+1)
    for src,dst in ((4,0),(6,1),(5,4)):
        a.mov_c(bit(A,src)); a.mov_bit_c(bit(Bn,dst))
    rd(TMP+2)
    a.mov_c(bit(A,2)); a.mov_bit_c(bit(Bn,2))
    a.mov_c(bit(A,1)); a.anl_c_not(bit(A,3)); a.anl_c_not(bit(A,7)); a.orl_c(bit(A,6)); a.mov_bit_c(bit(Bn,3))
    a.dptr(EPBUF+4); a.a_d(Bn); a.movx_w()
    a.d_imm(Bn,0); rd(TMP+1)
    for src,dst in ((3,0),(0,1),(1,2),(2,3)):
        a.mov_c(bit(A,src)); a.mov_bit_c(bit(Bn,dst))
    rd(TMP)
    a.mov_c(bit(A,3)); a.mov_bit_c(bit(Bn,6))
    a.mov_c(bit(A,1)); a.mov_bit_c(bit(Bn,7))
    a.dptr(EPBUF+5); a.a_d(Bn); a.movx_w()
    # sticks: R0..R3 = x lo, x hi, y lo, y hi
    for off,dst in ((None,6),(12,9)):
        for i in range(4): a.rn_imm(i,0)
        if off is None:
            for i in range(4): rd(MEM+i); a.rn_a(i)
        else:
            skip='rs_none'
            rd(TMP+2); a.jnb(bit(A,4),skip)
            for i in range(4): rd(TMP+off+i); a.rn_a(i)
            a.L(skip)
        a.a_rn(1); a.e(0x64,0x80); a.rn_a(1)
        a.a_rn(3); a.e(0x64,0x80); a.rn_a(3)
        a.a_rn(0); a.e(0xC4,0x54,0x0F); a.d_a(Bn); a.a_rn(1); a.e(0xC4,0x54,0xF0,0x45,Bn); a.dptr(EPBUF+dst); a.movx_w()
        a.a_rn(1); a.e(0xC4,0x54,0x0F); a.d_a(Bn); a.a_rn(2); a.e(0x54,0xF0,0x45,Bn); a.inc_dptr(); a.movx_w()
        a.a_rn(3); a.inc_dptr(); a.movx_w()
    a.ret()

    a.L('release')                  # controller dropped or joined: forget held input
    a.clr_a(); a.dptr(TMP); a.rn_imm(7,20)
    a.L('rel_l'); a.movx_w(); a.inc_dptr(); a.djnz(7,'rel_l')        # TMP..TMP+19
    a.lcall('clrmem'); wr(STREAM,1)
    for r in (0,1,2,3,4,5,6,7,Bn): a.e(0xC0,r)
    a.lcall('pump')
    for r in (Bn,7,6,5,4,3,2,1,0): a.e(0xD0,r)
    a.ret()

    # at USB start-up, before the host talks to us, set the Switch buffer layout
    a.L('usbinit')
    a.lcall('getmode'); a.jz('ui_go'); a.lcall('is_sw'); a.jz('ui_go')
    a.lcall('layout_switch')
    a.L('ui_go'); a.dptr(0xC7DE); a.ljmp(0x3072)

    # valid scratch redirect for the stock connect/neutral writers
    a.L('redir_n')
    a.lcall('getmode'); a.jz('rn_go'); a.lcall('is_sw'); a.jz('rn_go')
    wr(0x860B,0x87); wr(0x860C,0x40)
    a.L('rn_go'); a.dptr(0x860A); a.ljmp(0x2BB5)
    a.L('redir_s')
    a.lcall('getmode'); a.jz('rs_go'); a.lcall('is_sw'); a.jz('rs_go')
    wr(0x861A,0x87); wr(0x861B,0x40)
    a.L('rs_go'); a.dptr(0x8618); a.ljmp(0x2A9D)

    # USB buffer layout: OUT1 gets 64 bytes (stock gives 16)
    for name,vals in (('layout_switch',(0x20,0x40,0x48,0x50,0x58, 0x30,0x20,0x28,0x48,0x50,0x58)),
                      ('layout_stock', (0x20,0x28,0x30,0x38,0x40, 0x24,0x20,0x28,0x48,0x68,0x88))):
        a.L(name)
        if name=='layout_stock':        # undo the OUT1 interrupt that Switch mode enabled
            for adr in (0xC7AD,0xC7DF): a.dptr(adr); a.movx_r(); a.e(0x54,0xFD); a.movx_w()
        for adr,v in zip((0xC781,0xC782,0xC783,0xC784,0xC785, 0xC788,0xC789,0xC78A,0xC78B,0xC78C,0xC78D),vals): wr(adr,v)
        a.ret()

def build_code():
    a=Asm(BASE)

    # ---- descriptors --------------------------------------------------
    a.L('dev')
    a.lcall('getmode'); a.jnz('dev_x')
    a.dptr(0x8587); a.ljmp(0x32C4)
    a.L('dev_x')
    a.rn_imm(3,0xFF); a.dptr(TYPE); a.movx_r(); a.e(0x64,2); a.jnz('dev_n'); a.abs(0x90,'pdev'); a.sjmp('dev_p')
    a.L('dev_n'); a.lcall('is_sw'); a.jnz('dev_s')
    a.abs(0x90,'devdesc'); a.sjmp('dev_p')
    a.L('dev_s'); a.abs(0x90,'sdev')
    a.L('dev_p'); a.e(0xAA,DPH,0xA9,DPL)   # R2:R1 = DPTR
    a.ljmp(0x32CC)

    a.L('cfg')
    a.lcall('getmode'); a.jnz('cfg_x')
    a.dptr(0x858A); a.ljmp(0x32DF)
    a.L('cfg_x')
    a.rn_imm(3,0xFF); a.dptr(TYPE); a.movx_r(); a.e(0x64,2); a.jnz('cfg_n'); a.abs(0x90,'pcfg'); a.sjmp('cfg_p')
    a.L('cfg_n'); a.lcall('is_sw'); a.jnz('cfg_s')
    a.abs(0x90,'cfgdesc'); a.sjmp('cfg_p')
    a.L('cfg_s'); a.abs(0x90,'scfg')
    a.L('cfg_p'); a.e(0xAA,DPH,0xA9,DPL)
    a.dptr(0x85A9); a.movx_r(); a.rn_a(7)
    a.rn_imm(5,len(CONFIG))
    a.dptr(TYPE); a.movx_r(); a.jz('cfg_len'); a.rn_imm(5,len(SCONFIG))
    a.lcall('is_sw'); a.jnz('cfg_len'); a.rn_imm(5,len(PCONFIG))
    a.L('cfg_len'); a.a_rn(7); a.e(0xC3,0x9D); a.jnc('cfg_go')   # SUBB A,R5
    a.e(0x8F,0x05)                            # MOV R5,R7
    a.L('cfg_go'); a.ljmp(0x338E)

    # ---- HID report descriptor (Switch only) ---------------------------
    a.L('rdesc')
    a.lcall('getmode'); a.jz('rd_stock')
    a.dptr(TYPE); a.movx_r(); a.jz('rd_stock')
    a.dptr(0x85A6); a.movx_r(); a.e(0x64,0x22); a.jnz('rd_stock')
    a.rn_imm(3,0xFF); a.lcall('is_sw'); a.jz('rd_p'); a.abs(0x90,'rptdesc'); a.rn_imm(5,len(RPT)); a.sjmp('rd_c')
    a.L('rd_p'); a.abs(0x90,'prpt'); a.rn_imm(5,len(PRPT))
    a.L('rd_c'); a.e(0xAA,DPH,0xA9,DPL)
    a.dptr(0x85A9); a.movx_r(); a.rn_a(7)
    a.e(0xC3,0x9D); a.jnc('rd_go'); a.e(0x8F,0x05)
    a.L('rd_go'); a.ljmp(0x338E)
    a.L('rd_stock'); a.dptr(0x85A6); a.ljmp(0x32AD)

    # ---- "is my IN endpoint busy?" ------------------------------------
    a.L('busy')
    a.rn_a(6)
    a.lcall('getmode'); a.jz('busy_stock')
    a.e(0xB4,0xFF); a.rel('claimed')          # first controller heard takes over
    a.dptr(0x8440); a.movx_r(); a.e(0x04); a.dptr(MODE); a.movx_w()
    a.L('claimed')
    a.e(0x14); a.rn_a(7)                      # DEC A
    a.dptr(0x8440); a.movx_r(); a.e(0x6F)     # XRL A,R7
    a.jnz('busy_yes')
    a.lcall('is_sw'); a.jz('busy_x')
    for adr,v in ((0x8441,0x87),(0x8442,0x40),(0x8443,0x87),(0x8444,0x90)):
        a.dptr(adr); a.mov_a(v); a.movx_w()
    a.clr_a(); a.ljmp(0x3BFD)
    a.L('busy_x'); a.dptr(EPCS); a.movx_r(); a.ljmp(0x3BFD)
    a.L('busy_yes'); a.mov_a(2); a.ljmp(0x3BFD)   # other controllers: ignore
    a.L('busy_stock')
    a.d_rn(DPL,1); a.d_rn(DPH,6); a.movx_r()
    a.ljmp(0x3BFD)

    # ---- commit an input report ---------------------------------------
    a.L('commit')
    for r in (0xD0,0xE0,0xF0): a.e(0xC0,r)
    a.lcall('getmode'); a.jnz('c_x')
    a.dptr(0x8440); a.movx_r(); a.d_imm(0xF0,0x2A); a.e(0xA4)
    a.e(0x24,0x30); a.d_a(0x82); a.d_imm(0x83,0x81)        # state of this slot
    a.inc_dptr(); a.movx_r(); a.e(0x54,0x50,0x64,0x50); a.jnz('c_out')   # Start + Back
    a.dptr(0x8440); a.movx_r(); a.d_imm(0xF0,0x2A); a.e(0xA4)
    a.e(0x24,0x30); a.d_a(0x82); a.d_imm(0x83,0x81)
    a.movx_r(); a.jb(0xE6,'sel_x'); a.jb(0xE7,'sel_s'); a.jb(0xE5,'sel_p'); a.sjmp('c_out')   # X / A
    a.L('sel_x'); a.clr_a(); a.sjmp('sel')
    a.L('sel_p'); a.mov_a(2); a.sjmp('sel')
    a.L('sel_s'); a.mov_a(1)
    a.L('sel'); a.dptr(TYPE); a.movx_w()
    a.dptr(0x8440); a.movx_r(); a.e(0x04); a.dptr(MODE); a.movx_w()
    a.mov_a(0x5A); a.dptr(KEY); a.movx_w()
    a.lcall('clrmem')
    a.dptr(0xC7D6); a.movx_r(); a.e(0x44,0x08); a.movx_w()
    a.rn_imm(7,250); a.rn_imm(6,0); a.lcall(0x116E)
    a.dptr(0xC7D6); a.movx_r(); a.e(0x54,0xF7); a.movx_w()
    for r in (0xF0,0xE0,0xD0): a.e(0xD0,r)
    a.ret()
    a.L('c_out')
    for r in (0xF0,0xE0,0xD0): a.e(0xD0,r)
    a.dptr(0x8443); a.ljmp(0x3E9F)
    a.L('c_x')
    for r in (0xF0,0xE0,0xD0): a.e(0xD0,r)
    a.dptr(0x8440); a.movx_r(); a.d_imm(0xF0,0x2A); a.e(0xA4)
    a.e(0x24,0x30); a.d_a(0x82); a.d_imm(0x83,0x81)
    a.inc_dptr(); a.movx_r(); a.e(0x54,0x50,0x64,0x50); a.jz('held')   # Start + Back
    a.ljmp('no_ret')
    a.L('held')
    a.dptr(0x8440); a.movx_r(); a.d_imm(0xF0,0x2A); a.e(0xA4)
    a.e(0x24,0x30); a.d_a(0x82); a.d_imm(0x83,0x81)
    a.movx_r(); a.jb(0xE4,'to_steam'); a.jb(0xE6,'want_x'); a.jb(0xE7,'want_sw'); a.jb(0xE5,'want_p'); a.ljmp('no_ret')
    a.L('want_p'); a.dptr(TYPE); a.movx_r(); a.e(0x64,2); a.jnz('go_p'); a.ljmp('no_ret')
    a.L('go_p'); a.mov_a(2); a.dptr(TYPE); a.movx_w(); a.lcall('layout_stock'); a.ljmp('again')
    a.L('want_x'); a.dptr(TYPE); a.movx_r(); a.jnz('go_x'); a.ljmp('no_ret')    # already Xbox
    a.L('go_x'); a.clr_a(); a.dptr(TYPE); a.movx_w(); a.lcall('layout_stock'); a.sjmp('again')
    a.L('want_sw'); a.lcall('is_sw'); a.jz('go_sw'); a.ljmp('no_ret')   # already Switch
    a.L('go_sw'); a.mov_a(1); a.dptr(TYPE); a.movx_w(); a.lcall('layout_switch')
    a.L('again')                                          # reconnect as the new pad
    a.lcall('clrmem')
    a.dptr(0xC7D6); a.movx_r(); a.e(0x44,0x08); a.movx_w()
    a.rn_imm(7,250); a.rn_imm(6,0); a.lcall(0x116E)
    a.dptr(0xC7D6); a.movx_r(); a.e(0x54,0xF7); a.movx_w()
    a.ret()
    a.L('to_steam')
    a.clr_a(); a.dptr(MODE); a.movx_w()                   # back to Steam dongle
    a.lcall('layout_stock')
    a.mov_a(0x5A); a.dptr(KEY); a.movx_w()
    a.dptr(0xC7D6); a.movx_r(); a.e(0x44,0x08); a.movx_w()
    a.rn_imm(7,250); a.rn_imm(6,0); a.lcall(0x116E)
    a.dptr(0xC7D6); a.movx_r(); a.e(0x54,0xF7); a.movx_w()
    a.ret()
    a.L('no_ret')
    a.L('commit_x')
    # copy 16 bytes of controller state to TMP
    a.dptr(0x8440); a.movx_r(); a.d_imm(Bn,0x2A); a.e(0xA4)  # MUL AB
    a.e(0x24,0x30); a.rn_a(1); a.a_d(Bn); a.e(0x34,0x81); a.rn_a(2)
    a.rn_imm(3,16); a.rn_imm(4,TMP&255)
    a.L('copy')
    a.d_rn(DPL,1); a.d_rn(DPH,2); a.movx_r(); a.rn_a(5)
    a.d_rn(DPL,4); a.d_imm(DPH,TMP>>8); a.a_rn(5); a.movx_w()
    a.e(0x09); a.e(0xB9,0x00,0x01); a.e(0x0A)   # INC R1; CJNE R1,#0,+1; INC R2
    a.e(0x0C); a.djnz(3,'copy')
    a.L('xin')
    # left stick shares its two words with the left pad
    a.dptr(TMP+2); a.movx_r()
    a.jnb(bit(A,3),'is_stick')
    a.jb(bit(A,7),'stick_done')
    a.lcall('clrmem'); a.sjmp('stick_done')
    a.L('is_stick')
    for i in range(4):
        a.dptr(TMP+8+i); a.movx_r(); a.dptr(MEM+i); a.movx_w()
    a.L('stick_done')
    a.dptr(TYPE); a.movx_r(); a.jz('is_x'); a.e(0x64,2); a.jnz('not_p'); a.ljmp('ds4')
    a.L('not_p'); a.ljmp('switch')
    a.L('is_x')
    a.lcall('blank')
    # B = low button byte
    a.d_imm(Bn,0)
    a.dptr(TMP+1); a.movx_r()
    for src,dst in ((0,0),(3,1),(2,2),(1,3),(6,4),(4,5)):
        a.mov_c(bit(A,src)); a.mov_bit_c(bit(Bn,dst))
    a.dptr(TMP+2); a.movx_r()
    a.mov_c(bit(A,2)); a.mov_bit_c(bit(Bn,7))
    # L3 = stick click, or pad-click bit while the pad is idle
    a.mov_c(bit(A,1)); a.anl_c_not(bit(A,3)); a.anl_c_not(bit(A,7))
    a.orl_c(bit(A,6)); a.mov_bit_c(bit(Bn,6))
    a.dptr(EPBUF+2); a.a_d(Bn); a.movx_w()
    # B = high button byte
    a.d_imm(Bn,0)
    a.dptr(TMP+1); a.movx_r(); a.mov_c(bit(A,5)); a.mov_bit_c(bit(Bn,2))
    a.dptr(TMP); a.movx_r()
    for src,dst in ((3,0),(2,1),(7,4),(5,5),(6,6),(4,7)):
        a.mov_c(bit(A,src)); a.mov_bit_c(bit(Bn,dst))
    a.dptr(EPBUF+3); a.a_d(Bn); a.movx_w()
    for src,dst in [(TMP+3,4),(TMP+4,5)]+[(MEM+i,6+i) for i in range(4)]:
        a.dptr(src); a.movx_r(); a.dptr(EPBUF+dst); a.movx_w()
    a.dptr(TMP+2); a.movx_r(); a.jnb(bit(A,4),'send')       # right pad touched?
    for i in range(4):
        a.dptr(TMP+12+i); a.movx_r(); a.dptr(EPBUF+10+i); a.movx_w()
    a.L('send')
    a.dptr(0xC7DF); a.movx_r(); a.e(0x44,0x02); a.movx_w()  # accept rumble/LED
    a.dptr(0xC7C7); a.mov_a(0xFF); a.movx_w()               # and discard it
    a.dptr(EPBC); a.mov_a(20); a.movx_w()
    a.ret()

    a.L('switch')
    a.mov_a(1); a.dptr(STREAM); a.movx_w()
    a.e(0xC0,0xA8); a.e(0xC2,0xAF)          # PUSH IE; CLR EA
    a.lcall('pump')
    a.e(0xD0,0xA8); a.ret()

    # ---- neutral / connect-state reports -------------------------------
    a.L('neutral')                                  # replaces site in 2B8D
    a.lcall('getmode'); a.jnz('neu_x')
    a.dptr(0x860D); a.ljmp(0x2C6A)
    a.L('neu_x')
    a.e(0x14); a.rn_a(7); a.dptr(0x860A); a.movx_r(); a.e(0x6F); a.jnz('neu_skip')
    a.lcall('is_sw'); a.jz('neu_b'); a.lcall('release'); a.sjmp('neu_skip')
    a.L('neu_b'); a.lcall('sendblank')
    a.L('neu_skip'); a.ljmp(0x2C75)

    a.L('status')                                   # replaces site in 2A6E
    a.lcall('getmode'); a.jnz('st_x')
    a.d_rn(DPL,7); a.d_rn(DPH,6); a.mov_a(0x40); a.movx_w(); a.ljmp(0x2AF4)
    a.L('st_x')
    a.e(0x14); a.rn_a(7); a.dptr(0x8618); a.movx_r(); a.e(0x6F); a.jnz('st_skip')
    a.lcall('is_sw'); a.jz('st_b'); a.lcall('release'); a.sjmp('st_skip')
    a.L('st_b'); a.lcall('sendblank')
    a.L('st_skip'); a.ljmp(0x2AF4)

    a.L('lizard')                   # stock mouse/keyboard sender owns EP1
    a.lcall('getmode'); a.jz('liz_stock')
    a.lcall('is_sw'); a.jz('liz_stock')
    a.ljmp(0x1059)
    a.L('liz_stock'); a.dptr(SCS); a.ljmp(0x0FBB)

    a.L('strings')
    a.lcall('getmode'); a.jz('str_stock')
    a.lcall('is_sw'); a.jz('str_stock')
    a.dptr(0x85A7); a.movx_r(); a.e(0x14); a.jz('str_maker'); a.e(0x14); a.jz('str_prod')
    a.L('str_stock'); a.dptr(0x858D); a.ljmp(0x331E)
    a.L('str_maker'); a.abs(0x90,'smaker'); a.rn_imm(7,len(SMAKER)); a.sjmp('str_go')
    a.L('str_prod'); a.abs(0x90,'sprod'); a.rn_imm(7,len(SPRODUCT))
    a.L('str_go'); a.rn_imm(3,0xFF); a.e(0xAA,DPH,0xA9,DPL)
    a.dptr(0x85A9); a.movx_r(); a.rn_a(5)
    a.e(0xC3,0x9F); a.jc('str_send'); a.e(0x8F,0x05)      # R5=min(wLength,len)
    a.L('str_send'); a.ljmp(0x338E)

    # ---- helpers --------------------------------------------------------
    a.L('getmode')                  # A = mode, or 0 unless signed
    a.dptr(KEY); a.movx_r(); a.e(0x64,0x5A); a.jnz('gm_no')
    a.dptr(MODE); a.movx_r(); a.ret()
    a.L('gm_no')
    if BOOT_SWITCH:                 # RAM is zeroed at every start, so this runs once
        a.mov_a(1); a.dptr(TYPE); a.movx_w()
        a.mov_a(0x5A); a.dptr(KEY); a.movx_w()
        a.lcall('clrmem')
        a.mov_a(0xFF); a.dptr(MODE); a.movx_w(); a.ret()   # FF: no controller yet
    else: a.clr_a(); a.ret()
    a.L('clrmem')
    a.dptr(MEM); a.clr_a()
    for i in range(4): a.movx_w(); a.inc_dptr()
    a.ret()
    a.L('blank')                                    # 00 14 then 18 zeros
    a.dptr(EPBUF); a.clr_a(); a.movx_w(); a.inc_dptr(); a.mov_a(20); a.movx_w()
    a.clr_a(); a.rn_imm(7,18)
    a.L('blank_l'); a.inc_dptr(); a.movx_w(); a.djnz(7,'blank_l'); a.ret()
    a.L('sendblank')
    a.dptr(TYPE); a.movx_r(); a.e(0x64,2); a.jnz('sb_x')
    a.lcall('clrmem'); a.lcall('pblank'); a.ljmp('psend')
    a.L('sb_x')
    a.lcall('clrmem'); a.lcall('blank')
    a.dptr(EPBC); a.mov_a(20); a.movx_w(); a.ret()
    switch_code(a)

    a.L('is_sw')                    # A = 1 only in Switch mode
    a.dptr(TYPE); a.movx_r(); a.e(0x64,1); a.jz('isw_y'); a.clr_a(); a.ret()
    a.L('isw_y'); a.mov_a(1); a.ret()

    a.L('pblank')                   # neutral DualShock 4 report 1
    a.lcall('zero')
    for off,v in ((0,1),(1,0x80),(2,0x80),(3,0x80),(4,0x80),(5,8),(30,0x1B),(35,0x80),(39,0x80)):
        a.dptr(EPBUF+off); a.mov_a(v); a.movx_w()
    a.ret()
    a.L('psend'); a.dptr(EPBC); a.mov_a(64); a.movx_w(); a.ret()

    a.L('ds4')
    a.lcall('pblank')
    def put(off): a.dptr(EPBUF+off); a.movx_w()
    for src,off,x in ((MEM+1,1,0x80),(MEM+3,2,0x7F)):
        a.dptr(src); a.movx_r(); a.e(0x64,x); put(off)
    a.dptr(TMP+2); a.movx_r(); a.jnb(bit(A,4),'p_nopad')
    for src,off,x in ((TMP+13,3,0x80),(TMP+15,4,0x7F)):
        a.dptr(src); a.movx_r(); a.e(0x64,x); put(off)
    a.L('p_nopad')
    a.d_imm(Bn,0); a.dptr(TMP); a.movx_r()
    for src,dst in ((6,4),(7,5),(5,6),(4,7)):
        a.mov_c(bit(A,src)); a.mov_bit_c(bit(Bn,dst))
    a.dptr(TMP+1); a.movx_r(); a.e(0x54,0x0F); a.abs(0x90,'hat'); a.e(0x93); a.e(0x45,Bn); put(5)
    a.d_imm(Bn,0); a.dptr(TMP); a.movx_r()
    for src,dst in ((3,0),(2,1),(1,2),(0,3)):
        a.mov_c(bit(A,src)); a.mov_bit_c(bit(Bn,dst))
    a.dptr(TMP+1); a.movx_r()
    for src,dst in ((4,4),(6,5)):
        a.mov_c(bit(A,src)); a.mov_bit_c(bit(Bn,dst))
    a.dptr(TMP+2); a.movx_r()
    a.mov_c(bit(A,2)); a.mov_bit_c(bit(Bn,7))
    a.mov_c(bit(A,1)); a.anl_c_not(bit(A,3)); a.anl_c_not(bit(A,7)); a.orl_c(bit(A,6)); a.mov_bit_c(bit(Bn,6))
    a.a_d(Bn); put(6)
    a.d_imm(Bn,0); a.dptr(TMP+1); a.movx_r(); a.mov_c(bit(A,5)); a.mov_bit_c(bit(Bn,0)); a.a_d(Bn); put(7)
    for src,off in ((TMP+3,8),(TMP+4,9)):
        a.dptr(src); a.movx_r(); put(off)
    a.ljmp('psend')

    a.L('pdev'); a.e(*PDEVICE)
    a.L('pcfg'); a.e(*PCONFIG)
    a.L('prpt'); a.e(*PRPT)
    a.L('devdesc'); a.e(*DEVICE)
    a.L('sdev'); a.e(*SDEVICE)
    a.L('scfg'); a.e(*SCONFIG)
    a.L('rptdesc'); a.e(*RPT)
    a.L('hat'); a.e(8,0,2,1,6,7,8,0,4,8,3,2,5,6,4,8)
    a.L('cfgdesc'); a.e(*CONFIG)
    a.L('smaker'); a.e(*SMAKER)
    for n,d in (('r81',R81),('devinfo',DEVINFO),('pair1',PAIR1),('pair2',PAIR2),('pair3',PAIR3),('trig',TRIG),('spi',spi_table())):
        a.L(n); a.e(*d)
    a.L('sprod'); a.e(*SPRODUCT)
    return a.done(), a.lab

# site, original bytes, new target
SITES=[(0x32C1,'908587','dev'), (0x32DC,'90858a','cfg'), (0x3BF8,'8982f5','busy'),
       (0x3E9C,'908443','commit'), (0x2C67,'90860d','neutral'), (0x2AED,'8f828e','status'), (0x32AA,'9085a6','rdesc'), (0x0FB8,'90c7b6','lizard'), (0x331B,'90858d','strings'),
       (0x34AD,'90c7ab','sud'), (0x3505,'90c7a8','inirq'), (0x3584,'90c7a8','outirq'),
       (0x2BB2,'90860a','redir_n'), (0x2A9A,'908618','redir_s'), (0x306F,'90c7de','usbinit')]

def patch(stock):
    if hashlib.sha256(stock).hexdigest()!=STOCK_SHA:
        sys.exit('not the supported d0ggle.bin; refusing to patch')
    code,lab=build_code()
    img=bytearray(stock)+b'\xff'*(BASE-len(stock))+code
    assert len(img)<=0x7400,'would reach pairing storage'
    for site,orig,name in SITES:
        assert stock[site:site+3].hex()==orig
        img[site:site+3]=bytes([0x02,lab[name]>>8,lab[name]&255])
    assert img[0x34DE:0x34E0]==bytes.fromhex('d19b')
    img[0x34DE:0x34E0]=bytes(2)      # no suspend handler, as in test21
    return bytes(img),lab

if __name__=='__main__':
    out,_=patch(open(sys.argv[1],'rb').read())
    open(sys.argv[2],'wb').write(out)
    print(len(out),'bytes, sha256',hashlib.sha256(out).hexdigest())
