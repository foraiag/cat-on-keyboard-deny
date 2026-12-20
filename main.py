#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard — pure-stdlib cartoon renderer.

Shapes are rasterised at 2x and box-downscaled to a 1024x1024 PNG at
/output/entry.png. No network, no fonts, no third-party packages,
fully deterministic.
"""

import math, os, struct, zlib
S=2; W=H=1024*S
px=bytearray(W*H*3)
def _row(y,x0,x1,c):
    if y<0 or y>=H: return
    x0=max(0,x0); x1=min(W-1,x1)
    if x1<x0: return
    i=(y*W+x0)*3; px[i:i+(x1-x0+1)*3]=bytes(c)*(x1-x0+1)
def rect(x,y,w,h,c):
    for yy in range(int(y*S),int((y+h)*S)): _row(yy,int(x*S),int((x+w)*S)-1,c)
def ellipse(cx,cy,rx,ry,c,rot=0.0):
    cx,cy,rx,ry=cx*S,cy*S,rx*S,ry*S
    co,si=math.cos(rot),math.sin(rot)
    ex=math.sqrt((rx*co)**2+(ry*si)**2); ey=math.sqrt((rx*si)**2+(ry*co)**2)
    for yy in range(int(cy-ey),int(cy+ey)+1):
        dy=yy-cy; lo=None; hi=None
        # solve quadratic for x extent
        a=(co/rx)**2+(si/ry)**2; b=2*dy*co*si*(1/rx**2-1/ry**2); cc=(dy*si/rx)**2+(dy*co/ry)**2-1
        disc=b*b-4*a*cc
        if disc<0: continue
        sq=math.sqrt(disc); x0=cx+(-b-sq)/(2*a); x1=cx+(-b+sq)/(2*a)
        _row(yy,int(x0),int(x1),c)
def circle(cx,cy,r,c): ellipse(cx,cy,r,r,c)
def rrect(x,y,w,h,r,c):
    rect(x+r,y,w-2*r,h,c); rect(x,y+r,w,h-2*r,c)
    for cx,cy in [(x+r,y+r),(x+w-r,y+r),(x+r,y+h-r),(x+w-r,y+h-r)]: circle(cx,cy,r,c)
def poly(pts,c):
    ys=[p[1] for p in pts]
    for yy in range(int(min(ys)*S),int(max(ys)*S)+1):
        y=yy/S; xs=[]
        for i in range(len(pts)):
            x1,y1=pts[i]; x2,y2=pts[(i+1)%len(pts)]
            if (y1<=y<y2) or (y2<=y<y1): xs.append(x1+(y-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0,len(xs)-1,2): _row(yy,int(xs[i]*S),int(xs[i+1]*S),c)
def line(x1,y1,x2,y2,w,c):
    n=max(2,int(math.hypot(x2-x1,y2-y1)*2))
    for i in range(n+1):
        t=i/n; circle(x1+(x2-x1)*t,y1+(y2-y1)*t,w/2,c)
def arc(cx,cy,r,a0,a1,w,c):
    n=max(8,int(abs(a1-a0)*r/4))
    for i in range(n+1):
        a=a0+(a1-a0)*i/n; circle(cx+r*math.cos(a),cy+r*math.sin(a),w/2,c)
def ring(cx,cy,rx,ry,w,c,rot=0.0):
    n=140
    for i in range(n+1):
        a=2*math.pi*i/n
        x,y=rx*math.cos(a),ry*math.sin(a)
        circle(cx+x*math.cos(rot)-y*math.sin(rot),cy+x*math.sin(rot)+y*math.cos(rot),w/2,c)
FONT={
'A':"01110 10001 10001 11111 10001 10001 10001",'B':"11110 10001 10001 11110 10001 10001 11110",
'C':"01110 10001 10000 10000 10000 10001 01110",'D':"11100 10010 10001 10001 10001 10010 11100",
'E':"11111 10000 10000 11110 10000 10000 11111",'F':"11111 10000 10000 11110 10000 10000 10000",
'G':"01110 10001 10000 10111 10001 10001 01111",'H':"10001 10001 10001 11111 10001 10001 10001",
'I':"01110 00100 00100 00100 00100 00100 01110",'J':"00111 00010 00010 00010 00010 10010 01100",
'K':"10001 10010 10100 11000 10100 10010 10001",'L':"10000 10000 10000 10000 10000 10000 11111",
'M':"10001 11011 10101 10101 10001 10001 10001",'N':"10001 11001 10101 10011 10001 10001 10001",
'O':"01110 10001 10001 10001 10001 10001 01110",'P':"11110 10001 10001 11110 10000 10000 10000",
'Q':"01110 10001 10001 10001 10101 10010 01101",'R':"11110 10001 10001 11110 10100 10010 10001",
'S':"01111 10000 10000 01110 00001 00001 11110",'T':"11111 00100 00100 00100 00100 00100 00100",
'U':"10001 10001 10001 10001 10001 10001 01110",'V':"10001 10001 10001 10001 10001 01010 00100",
'W':"10001 10001 10001 10101 10101 10101 01010",'X':"10001 01010 00100 00100 00100 01010 10001",
'Y':"10001 10001 01010 00100 00100 00100 00100",'Z':"11111 00001 00010 00100 01000 10000 11111",
';':"00000 00100 00100 00000 00100 00100 01000",',':"00000 00000 00000 00000 00100 00100 01000",
'.':"00000 00000 00000 00000 00000 00100 00100",' ':"00000 00000 00000 00000 00000 00000 00000",
'!':"00100 00100 00100 00100 00100 00000 00100",
}
def text(x,y,s,scale,c,spacing=1):
    cx=x
    for ch in s.upper():
        glyph=FONT.get(ch,FONT[' ']).split()
        for r,row in enumerate(glyph):
            for col,bit in enumerate(row):
                if bit=='1': rect(cx+col*scale,y+r*scale,scale,scale,c)
        cx+=(5+spacing)*scale
    return cx
def save():
    # box downscale 2x
    out=bytearray(1024*1024*3)
    for y in range(1024):
        for x in range(1024):
            i=(y*1024+x)*3
            for k in range(3):
                out[i+k]=(px[((2*y)*W+2*x)*3+k]+px[((2*y)*W+2*x+1)*3+k]+px[((2*y+1)*W+2*x)*3+k]+px[((2*y+1)*W+2*x+1)*3+k])//4
    raw=b''.join(b'\x00'+bytes(out[y*1024*3:(y+1)*1024*3]) for y in range(1024))
    def chunk(t,d):
        ch=t+d; return struct.pack('>I',len(d))+ch+struct.pack('>I',zlib.crc32(ch)&0xffffffff)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1024,1024,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw,6))+chunk(b'IEND',b'')
    dest='/output/entry.png' if os.path.isdir('/output') else os.path.join(os.path.dirname(os.path.abspath(__file__)),'output','entry.png')
    os.makedirs(os.path.dirname(dest),exist_ok=True)
    open(dest,'wb').write(png)
    print('wrote',dest,len(png),'bytes')

# --- palette ---
INK=(43,32,48); TEAL=(18,74,92); TEAL_D=(12,52,68); GLOW=(190,240,235); SCREEN=(235,252,246)
ORANGE=(244,140,52); ORANGE_D=(214,102,30); CREAM=(255,238,214); PINK=(248,150,160)
RED=(220,60,60); KEY=(238,234,222); KEY_D=(196,190,172); DESK=(120,76,48); GOLD=(250,200,70)

# background: night room, screen glow
rect(0,0,1024,1024,TEAL_D)
for i in range(16): rect(0,i*64,1024,32,TEAL if i%2==0 else TEAL_D)
ellipse(300,270,360,300,(30,110,125))
# desk
rect(0,800,1024,224,DESK); rect(0,800,1024,18,(150,98,60))

# monitor (left, behind cat) with gibberish email
rrect(36,54,540,420,26,INK)
rrect(58,76,496,376,14,SCREEN)
rect(58,76,496,54,(170,225,220))
circle(92,103,13,RED); circle(132,103,13,GOLD); circle(172,103,13,(90,200,130))
text(84,152,"DEAR BOSS,",5,(90,110,120))
text(84,206,"ASDFJKL;QWE",6,INK)
text(84,268,"ZXCVBNM,,,,",6,INK)
text(84,330,"QWERTYUIOP;",6,(120,130,140))
# SENT stamp, tilted ring + word
ring(188,398,86,50,9,RED,-0.28)
text(138,380,"SENT",6,RED)
rect(262,474,90,64,INK); rrect(196,532,220,20,8,INK)

# cat tail curling in from left, striped, tip on desk
for i in range(41):
    t=i/40; x=120+330*t; y=760-150*math.sin(t*2.4)+40*t
    circle(x,y,34,ORANGE if (i//5)%2==0 else ORANGE_D)

# cat body sitting behind keyboard
ellipse(668,700,272,252,ORANGE)
ellipse(668,742,168,176,CREAM)
for dx in (-190,-120,120,190): arc(668+dx,640,44,0.4,2.6,13,ORANGE_D)
# head
poly([(500,268),(540,110),(648,208)],ORANGE)   # left ear
poly([(836,268),(796,110),(688,208)],ORANGE)   # right ear
poly([(528,240),(550,152),(612,208)],PINK)
poly([(808,240),(786,152),(724,208)],PINK)
circle(668,382,216,ORANGE)
ellipse(668,452,150,104,CREAM)                  # muzzle
for dx in (-72,0,72): line(668+dx,182,668+dx,238,15,ORANGE_D)  # forehead stripes
for dx in (-196,196):
    line(668+dx,382,668+dx*0.82,382,13,ORANGE_D)
    line(668+dx,442,668+dx*0.84,430,13,ORANGE_D)
# halo, tilted: innocence claimed
ring(668,128,104,30,15,GOLD,-0.16)
# huge innocent eyes looking up-left at viewer
for cx in (584,752):
    ellipse(cx,368,58,72,(255,255,255))
    circle(cx-16,344,27,INK); circle(cx-26,330,10,(255,255,255))
    arc(cx,300,58,3.5,5.9,10,INK)               # raised brow
circle(668,438,17,PINK)                          # nose
ellipse(668,492,24,30,(120,50,60))               # small shocked o mouth
ellipse(668,502,14,16,PINK)
for sgn in (-1,1):                               # whiskers
    for dy,tilt in [(-16,-26),(4,0),(24,26)]:
        line(668+sgn*70,452+dy,668+sgn*252,452+dy+tilt,6,(255,250,240))
ellipse(522,468,42,24,PINK); ellipse(814,468,42,24,PINK)  # blush

# keyboard foreground: cat is sitting ON it
poly([(70,1024),(120,796),(904,796),(954,1024)],(52,46,72))
poly([(120,796),(904,796),(954,1024),(70,1024)],(66,58,92))
for row in range(3):
    y=824+row*58; inset=row*16
    for col in range(11):
        x=140+inset+col*68
        rrect(x,y,56,42,8,KEY if (row+col)%5 else KEY_D)
rrect(330,982,364,34,9,KEY)                      # spacebar

# planted paw pressing a glowing red key (the crime, still in progress)
ellipse(512,872,58,44,RED)                      # depressed key glow
line(560,690,520,836,86,ORANGE)                  # foreleg
ellipse(512,856,72,52,ORANGE)                    # paw on keys
for dx in (-42,-14,14,42): circle(512+dx,838,15,CREAM)
ellipse(512,872,26,18,PINK)                      # toe bean

# other paw raised in denial, palm to viewer
line(856,668,922,548,82,ORANGE)
circle(932,512,64,ORANGE)
for dx,dy in [(-38,-34),(0,-48),(38,-34)]: circle(932+dx,512+dy,19,ORANGE)
ellipse(932,528,28,22,PINK)
for dx in (-34,0,34): circle(932+dx,486,11,PINK)
for r in (96,126): arc(920,512,r,-1.2,0.5,9,GLOW)  # denial wave arcs

save()
