"""Minimal 8051 emulator, enough to run the dongle firmware. No radio."""
ACC,B,PSW,SP,DPL,DPH,DPL1,DPH1,DPS,MPAGE=0xE0,0xF0,0xD0,0x81,0x82,0x83,0x84,0x85,0x92,0xC9
class CPU:
    def __init__(self,code):
        self.code=bytearray(code)+bytearray(0x8000-len(code))
        self.iram=bytearray(256); self.sfr=bytearray(256); self.x=bytearray(0x10000)
        self.sfr[SP]=7; self.sfr[MPAGE]=0x80; self.pc=0; self.hooks={}; self.xlog=[]
    # registers and memory
    def rb(self): return self.sfr[PSW]&0x18
    def r(self,n): return self.iram[self.rb()+n]
    def sr(self,n,v): self.iram[self.rb()+n]=v&255
    def d(self,a):
        if a<0x80: return self.iram[a]
        if a in(DPL,DPH) and self.sfr[DPS]&1: a=DPL1 if a==DPL else DPH1
        if a==PSW: return (self.sfr[PSW]&0xFE)|(bin(self.sfr[ACC]).count('1')&1)
        return self.sfr[a]
    def sd(self,a,v):
        v&=255
        if a<0x80: self.iram[a]=v; return
        if a in(DPL,DPH) and self.sfr[DPS]&1: a=DPL1 if a==DPL else DPH1
        self.sfr[a]=v
    def bitloc(self,b):
        return (0x20+(b>>3),b&7) if b<0x80 else (b&0xF8,b&7)
    def bit(self,b):
        a,n=self.bitloc(b); return (self.d(a)>>n)&1
    def sbit(self,b,v):
        a,n=self.bitloc(b); self.sd(a,(self.d(a)&~(1<<n))|((1 if v else 0)<<n))
    @property
    def c(self): return self.sfr[PSW]>>7
    @c.setter
    def c(self,v): self.sfr[PSW]=(self.sfr[PSW]&0x7F)|(0x80 if v else 0)
    @property
    def a(self): return self.sfr[ACC]
    @a.setter
    def a(self,v): self.sfr[ACC]=v&255
    @property
    def dptr(self): return self.d(DPH)<<8|self.d(DPL)
    @dptr.setter
    def dptr(self,v): self.sd(DPH,v>>8); self.sd(DPL,v)
    def push(self,v):
        self.sfr[SP]=(self.sfr[SP]+1)&255; self.iram[self.sfr[SP]]=v&255
    def pop(self):
        v=self.iram[self.sfr[SP]]; self.sfr[SP]=(self.sfr[SP]-1)&255; return v
    def xr(self,a):
        return self.code[a] if a<0x8000 else self.x[a]
    def xw(self,a,v):
        if 0xC000<=a: self.xlog.append((a,v))
        if a>=0x8000: self.x[a]=v
    def fetch(self):
        v=self.code[self.pc]; self.pc+=1; return v
    def rel(self,o): return (self.pc+(o-256 if o>127 else o))&0xFFFF
    def add(self,v,cy):
        a=self.a; s=a+v+cy
        ac=((a&15)+(v&15)+cy)>15; ov=((~(a^v))&(a^s)&0x80)!=0
        self.sfr[PSW]=(self.sfr[PSW]&0x3B)|(0x80 if s>255 else 0)|(0x40 if ac else 0)|(4 if ov else 0)
        self.a=s
    def sub(self,v):
        a=self.a; cy=self.c; s=a-v-cy
        ac=((a&15)-(v&15)-cy)<0; ov=(((a^v)&(a^s))&0x80)!=0
        self.sfr[PSW]=(self.sfr[PSW]&0x3B)|(0x80 if s<0 else 0)|(0x40 if ac else 0)|(4 if ov else 0)
        self.a=s
    def step(self):
        o=self.fetch(); hi=o>>4; lo=o&15
        if o&0x1F in(1,0x11):
            t=self.fetch(); tgt=(self.pc&0xF800)|((o>>5)<<8)|t
            if o&0x10: self.push(self.pc&255); self.push(self.pc>>8)
            self.pc=tgt; return
        if lo>=4 and hi in(0,1,2,3,4,5,6,9,0xC,0xD,0xE,0xF,7,8,0xA,0xB):
            if self.regop(o,hi,lo): return
        if o==0: return
        if o==0x02 or o==0x12:
            h=self.fetch(); l=self.fetch()
            if o==0x12: self.push(self.pc&255); self.push(self.pc>>8)
            self.pc=h<<8|l
        elif o in(0x22,0x32): h=self.pop(); l=self.pop(); self.pc=h<<8|l
        elif o==0x03: self.a=(self.a>>1)|(self.a<<7)
        elif o==0x13: c=self.a&1; self.a=(self.a>>1)|(self.c<<7); self.c=c
        elif o==0x23: self.a=(self.a<<1)|(self.a>>7)
        elif o==0x33: c=self.a>>7; self.a=(self.a<<1)|self.c; self.c=c
        elif o in(0x10,0x20,0x30):
            b=self.fetch(); t=self.rel(self.fetch()); v=self.bit(b)
            if o==0x30: v^=1
            if v:
                if o==0x10: self.sbit(b,0)
                self.pc=t
        elif o in(0x40,0x50,0x60,0x70,0x80):
            t=self.rel(self.fetch())
            if {0x40:self.c,0x50:not self.c,0x60:self.a==0,0x70:self.a!=0,0x80:1}[o]: self.pc=t
        elif o in(0x42,0x52,0x62,0x43,0x53,0x63):
            a=self.fetch(); v=self.a if o&1==0 else self.fetch(); x=self.d(a)
            self.sd(a,x|v if hi==4 else x&v if hi==5 else x^v)
        elif o==0x72: self.c=self.c|self.bit(self.fetch())
        elif o==0xA0: self.c=self.c|(self.bit(self.fetch())^1)
        elif o==0x82: self.c=self.c&self.bit(self.fetch())
        elif o==0xB0: self.c=self.c&(self.bit(self.fetch())^1)
        elif o==0x92: self.sbit(self.fetch(),self.c)
        elif o==0xA2: self.c=self.bit(self.fetch())
        elif o==0xB2: b=self.fetch(); self.sbit(b,self.bit(b)^1)
        elif o==0xB3: self.c=self.c^1
        elif o==0xC2: self.sbit(self.fetch(),0)
        elif o==0xC3: self.c=0
        elif o==0xD2: self.sbit(self.fetch(),1)
        elif o==0xD3: self.c=1
        elif o==0x73: self.pc=(self.a+self.dptr)&0xFFFF
        elif o==0x83: self.a=self.code[(self.a+self.pc)&0xFFFF]
        elif o==0x93: self.a=self.code[(self.a+self.dptr)&0xFFFF]
        elif o==0x90: h=self.fetch(); self.dptr=h<<8|self.fetch()
        elif o==0xA3: self.dptr=(self.dptr+1)&0xFFFF
        elif o==0xA4:
            p=self.a*self.sfr[B]; self.a=p; self.sfr[B]=p>>8; self.c=0
        elif o==0x84:
            b=self.sfr[B]; self.c=0
            if b: q,m=divmod(self.a,b); self.a=q; self.sfr[B]=m
        elif o==0xC0: self.push(self.d(self.fetch()))
        elif o==0xD0: a=self.fetch(); self.sd(a,self.pop())
        elif o==0xE0: self.a=self.xr(self.dptr)
        elif o==0xF0: self.xw(self.dptr,self.a)
        elif o in(0xE2,0xE3): self.a=self.xr(self.sfr[MPAGE]<<8|self.r(o&1))
        elif o in(0xF2,0xF3): self.xw(self.sfr[MPAGE]<<8|self.r(o&1),self.a)
        elif o==0xC4: self.a=(self.a<<4)|(self.a>>4)
        elif o==0xE4: self.a=0
        elif o==0xF4: self.a=self.a^255
        else: raise Exception('opcode %02X at %04X'%(o,self.pc-1))
    def regop(self,o,hi,lo):
        if o in(0x84,0xA4,0xC4,0xD4,0xE4,0xF4,0x05,0x15) and o not in(0x05,0x15): return False
        if o==0xA5: return False
        def operand():
            if lo==5: a=self.fetch(); return (lambda:self.d(a)),(lambda v:self.sd(a,v))
            if lo in(6,7): p=self.r(lo&1); return (lambda:self.iram[p]),(lambda v:self.iram.__setitem__(p,v&255))
            return (lambda:self.r(o&7)),(lambda v:self.sr(o&7,v))
        if hi in(0,1):
            if lo==4: self.a=self.a+(1 if hi==0 else -1)
            else:
                g,s=operand(); s(g()+(1 if hi==0 else -1))
        elif hi in(2,3,4,5,6,9):
            if lo==4: v=self.fetch()
            else: v=operand()[0]()
            if hi==2: self.add(v,0)
            elif hi==3: self.add(v,self.c)
            elif hi==4: self.a=self.a|v
            elif hi==5: self.a=self.a&v
            elif hi==6: self.a=self.a^v
            else: self.sub(v)
        elif hi==7:
            if lo==4: self.a=self.fetch()
            else:
                s=operand()[1]; s(self.fetch())
        elif hi==8:
            if lo==4: return False
            v=operand()[0](); dst=self.fetch(); self.sd(dst,v)
        elif hi==0xA:
            if lo in(4,5): return False
            s=operand()[1]; s(self.d(self.fetch()))
        elif hi==0xB:
            if lo==4: l,v=self.a,self.fetch()
            elif lo==5: l,v=self.a,self.d(self.fetch())
            else: l=operand()[0](); v=self.fetch()
            t=self.rel(self.fetch()); self.c=1 if l<v else 0
            if l!=v: self.pc=t
        elif hi==0xC:
            g,s=operand(); t=g(); s(self.a); self.a=t
        elif hi==0xD:
            if lo==4: return False
            if lo in(6,7):
                p=self.r(lo&1); m=self.iram[p]; self.iram[p]=(m&0xF0)|(self.a&15); self.a=(self.a&0xF0)|(m&15)
            else:
                g,s=operand(); t=self.rel(self.fetch()); v=(g()-1)&255; s(v)
                if v: self.pc=t
        elif hi==0xE: self.a=operand()[0]()
        elif hi==0xF: operand()[1](self.a)
        return True
    # helpers
    def run(self,limit,until=()):
        for i in range(limit):
            if self.pc in until: return True
            h=self.hooks.get(self.pc)
            if h: h(self)
            self.step()
        return False
    def call(self,addr,limit=3000000,**regs):
        for k,v in regs.items(): self.sr(int(k[1]),v)
        self.push(0xFE); self.push(0x7F); ret=self.pc; self.pc=addr
        assert self.run(limit,until=(0x7FFE,)),'no return, pc=%04X'%self.pc
