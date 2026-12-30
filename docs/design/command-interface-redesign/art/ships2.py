import math, re, zlib, importlib.util
spec=importlib.util.spec_from_file_location("ships",__import__("os").path.join(__import__("os").path.dirname(__file__),"ships.py")); S=importlib.util.module_from_spec(spec)
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(S)
G,FR,HULLS,ACC,CC=S.G,S.FR,S.HULLS,S.ACC,S.CC
KIND=[("MINERAL_PROCESSOR","m_mineral"),("GAS_PROCESSOR","m_gas"),("CARGO_HOLD","m_cargo"),("CREW_QUARTERS","m_crew"),("ENVOY","m_envoy"),("PASSENGER","m_passenger"),("MICRO_REFINERY","m_micro"),("ORE_REFINERY","m_ore"),("FUEL_REFINERY","m_fuel"),("SCIENCE_LAB","m_lab"),("JUMP_DRIVE","m_jump"),("WARP_DRIVE","m_warp"),("SHIELD_GENERATOR","m_shield"),
 ("GAS_SIPHON","t_siphon"),("SURVEYOR","t_surveyor"),("SENSOR_ARRAY","t_sensor"),("MINING_LASER","t_mining"),("LASER_CANNON","t_laser"),("MISSILE_LAUNCHER","t_missile"),("TURRET","t_turret")]
def parse(fit):
    mods,mnts=[],[]
    for s in fit:
        tier=len(re.search(r'_(I+)$',s).group(1))
        k=next(v for a,v in KIND if a in s)
        (mods if s.startswith("MODULE") else mnts).append((k,tier))
    return mods,mnts
def livery(name):
    hv=zlib.crc32(name.encode()); return HULLS[hv%3], ACC[(hv>>3)%len(ACC)]
def glyph(px,x0,y0,key,main,acc="#fff2b0"):
    for y,row in enumerate(G[key].split('/')):
        for x,ch in enumerate(row):
            if ch!='.': px[(x0+x,y0+y)]=main if ch=='x' else acc
def rect(px,x0,y0,w,h,col):
    for y in range(y0,y0+h):
        for x in range(x0,x0+w): px[(x,y)]=col
def frame_rect(px,x0,y0,w,h,col):
    for x in range(x0,x0+w): px[(x,y0)]=col; px[(x,y0+h-1)]=col
    for y in range(y0,y0+h): px[(x0,y)]=col; px[(x0+w-1,y)]=col
def profile(L,W,nose,tail):
    def hw(r):
        t=r/(L-1)
        if t<nose: return max(1.5,W*(t/nose)**.75)
        if t>1-tail: return W*(1-.3*(t-(1-tail))/tail)
        return W
    return hw
# ---------- B · blueprint: hull outline, slots inside, hardpoints outside
def blueprint(name,fit,slots=8,points=5):
    mods,mnts=parse(fit); hull,acc=livery(name); px={}
    L=70; W=15.5; hw=profile(L,W,.34,.18)
    for r in range(L):
        w=round(hw(r))
        for x in range(-w,w+1): px[(x,r)]="#3b4a8c" if abs(x)==w or r in (0,L-1) else "#0a0f1e"
    for sx in (-1,1):   # stub wings
        for r in range(40,52):
            e=round(6*((r-39)/12))
            for x in range(round(hw(r))+1,round(hw(r))+e+1): px[(sx*x,r)]="#3b4a8c" if x==round(hw(r))+e or r==51 else "#0a0f1e"
    for i in range(slots):
        x0=-10 if i%2==0 else 1; y0=15+(i//2)*10
        if i<len(mods):
            k,t=mods[i]; rect(px,x0,y0,9,9,"#1a1408"); frame_rect(px,x0,y0,9,9,"#ffbb88"); glyph(px,x0+1,y0+1,k,"#ffbb88")
            for p in range(t): px[(x0+1+p*2,y0+8)]="#fff2b0"
        else:
            for q in range(0,9,2):
                for p in ((x0+q,y0),(x0+q,y0+8),(x0,y0+q),(x0+8,y0+q)): px[p]="#33406f"
    pts=[(-4,-12),(-27,12),(18,12),(-33,38),(24,38)][:points]
    anchors=[(0,0),(-9,18),(9,18),(-19,45),(19,45)]
    for i,(x0,y0) in enumerate(pts):
        ax,ay=anchors[i]; cx,cy=x0+4,y0+4
        n=max(abs(ax-cx),abs(ay-cy))
        for s in range(n+1): px.setdefault((round(cx+(ax-cx)*s/n),round(cy+(ay-cy)*s/n)),"#33406f")
        if i<len(mnts):
            k,t=mnts[i]; rect(px,x0,y0,9,9,"#0b1026"); frame_rect(px,x0,y0,9,9,"#7788ff"); glyph(px,x0+1,y0+1,k,"#7788ff")
            for p in range(t): px[(x0+1+p*2,y0+8)]="#fff2b0"
        else:
            for q in range(0,9,2):
                for p in ((x0+q,y0),(x0+q,y0+8),(x0,y0+q),(x0+8,y0+q)): px[p]="#33406f"
    rect(px,-4,57,9,9,"#160d22"); frame_rect(px,-4,57,9,9,"#cc88ff"); glyph(px,-3,58,"r_fission","#cc88ff")
    rect(px,-4,72,9,9,"#1f1300"); frame_rect(px,-4,72,9,9,"#ff9900"); glyph(px,-3,73,"e_ion","#ff9900")
    for r in range(67,72): px[(0,r)]="#33406f"
    for x in range(-3,4): px[(x,2)]=acc
    return px
# ---------- D · assembled from blocks: every module is a visible block on a spine
def block(px,x0,y0,k,t,hull):
    H1,H2,H3=hull[1],hull[2],hull[3]
    if k=="m_cargo":
        s={1:5,2:7,3:9}[t]; o=(9-s)//2
        rect(px,x0+o,y0+o,s,s,"#86672c"); frame_rect(px,x0+o,y0+o,s,s,"#3a2a12")
        for q in range(o+1,o+s-1): px[(x0+q,y0+4)]="#d6b473"; px[(x0+4,y0+q)]="#d6b473"
        if t==3:
            for q in range(1,8): px[(x0+q,y0+2)]="#b08c45"; px[(x0+q,y0+6)]="#b08c45"
        return
    rect(px,x0,y0,9,9,H2); frame_rect(px,x0,y0,9,9,H1)
    if k in("m_crew","m_passenger","m_envoy"):
        rows=(2,4,6) if k=="m_passenger" else (2,5)
        for r in rows:
            for q in (2,4,6): px[(x0+q,y0+r)]="#ffe9a8"
        if k=="m_envoy": frame_rect(px,x0,y0,9,9,"#ffcc33")
    elif k=="m_mineral":
        for i in range(4):
            for q in range(1+i,8-i): px[(x0+q,y0+1+i)]="#ff9966"
        rect(px,x0+3,y0+6,3,2,"#7a2408")
    elif k=="m_gas":
        for a in range(0,360,20): px[(x0+4+round(3*math.cos(math.radians(a))),y0+4+round(3*math.sin(math.radians(a))))]="#57e0d8"
        rect(px,x0+3,y0+3,3,3,"#1d7f6b")
    elif k in("m_micro","m_ore","m_fuel"):
        rect(px,x0+1,y0+1,7,7,"#1a0d0c"); s={"m_micro":1,"m_ore":3,"m_fuel":3}[k]; c="#ffcc33" if k=="m_fuel" else "#ff9f33"
        rect(px,x0+4-s//2,y0+4-s//2,s,s,c); px[(x0+2,y0+1)]=H3; px[(x0+6,y0+1)]=H3
    elif k=="m_lab":
        for a in range(0,360,20): px[(x0+4+round(3*math.cos(math.radians(a))),y0+4+round(3*math.sin(math.radians(a))))]="#f5f6fa"
        rect(px,x0+3,y0+3,3,3,"#7788ff")
    elif k in("m_jump","m_warp"):
        c="#cc88ff" if k=="m_jump" else "#7788ff"
        for a in range(0,360,15): px[(x0+4+round(3.4*math.cos(math.radians(a))),y0+4+round(3.4*math.sin(math.radians(a))))]=c
        px[(x0+4,y0+4)]="#f5f6fa"
    elif k=="m_shield":
        for a in range(200,341,10): px[(x0+4+round(3.5*math.cos(math.radians(a))),y0+6+round(4*math.sin(math.radians(a))))]="#7788ff"
        rect(px,x0+3,y0+5,3,3,"#33408f")
def assembled(name,fit):
    mods,mnts=parse(fit); hull,acc=livery(name); px={}
    for r in range(12):                       # cockpit block
        w=min(6,1+r//2+ (1 if r>3 else 0))
        for x in range(-w,w+1): px[(x,r)]=hull[0] if abs(x)==w or r==0 else (hull[4] if x<-1 else hull[2] if x>1 else hull[3])
    rect(px,-1,4,3,2,"#9fe8ff")
    for x in range(-5,6): px[(x,10)]=acc
    rows=math.ceil(len(mods)/2); y=12
    for i in range(rows):
        rect(px,-1,y,3,10,hull[1]); px[(0,y+5)]=acc
        pair=mods[i*2:i*2+2]
        if len(pair)>0: block(px,-11,y,pair[0][0],pair[0][1],hull); px[(-2,y+4)]=hull[1]
        if len(pair)>1: block(px,2,y,pair[1][0],pair[1][1],hull)
        y+=10
    # tail: reactor glow and engines
    rect(px,-5,y,11,5,hull[2]); frame_rect(px,-5,y,11,5,hull[0]); rect(px,-1,y+1,3,3,"#cc88ff")
    for ex in (-3,3):
        rect(px,ex-1,y+5,3,2,hull[1]); px[(ex,y+7)]="#ffcc33"; px[(ex,y+8)]="#ff9900"
    # mounts drawn as the things they are
    names=[k for k,_ in mnts]
    if "t_mining" in names:
        t=dict(mnts)["t_mining"]
        for r in range(-3-2*t,0): px[(0,r)]=hull[3]
        px[(0,-4-2*t)]="#ffcc33"; px[(0,-5-2*t)]="#fff2b0"
    if "t_siphon" in names:
        for sx in (-1,1):
            for i in range(5): px[(sx*(3+i),-1-i//2)]="#57e0d8"
    if "t_surveyor" in names:
        for a in range(0,360,15): px[(-11+round(3.4*math.cos(math.radians(a))),4+round(3.4*math.sin(math.radians(a))))]="#a9b4ff"
        px[(-11,4)]="#f5f6fa"
        for x in range(-7,-4): px[(x,6)]=hull[1]
    if "t_sensor" in names:
        for i in range(7): px[(6+i,7-i)]="#cc88ff"
        px[(13,0)]="#f5f6fa"
    for wk in ("t_turret","t_laser","t_missile"):
        if wk in names:
            sx=-1 if wk=="t_turret" else 1
            rect(px,sx*8-1,3,3,3,hull[1]); 
            for r in range(-1,3): px[(sx*8,r)]=hull[3]
            px[(sx*8,-2)]="#dd4444"
    return px
# ---------- C · side view: nose to the right, cargo under the belly
def side(name,fit):
    mods,mnts=parse(fit); hull,acc=livery(name); px={}; names=[k for k,_ in mnts]
    n=max(4,len(mods)); seg=7; Lb=n*seg; nose=16
    def hh(x):                                  # half height along the length
        if x<Lb: return 7
        t=(x-Lb)/nose; return max(1,round(7*(1-t**1.4)))
    for x in range(Lb+nose):
        h=hh(x)
        for y in range(-h,h+1): px[(x,y)]=hull[0] if abs(y)==h else (hull[4] if y<-2 else hull[2] if y>2 else hull[3])
    for x in range(0,Lb+6): px[(x,0)]=acc if x%2==0 else hull[3]
    rect(px,Lb+3,-4,5,2,"#9fe8ff")
    TINT={"m_cargo":"#b08c45","m_crew":"#ffe9a8","m_envoy":"#ffcc33","m_passenger":"#ffe9a8","m_mineral":"#ff9966","m_gas":"#57e0d8","m_micro":"#ff9f33","m_ore":"#ff9f33","m_fuel":"#ffcc33","m_lab":"#f5f6fa","m_jump":"#cc88ff","m_warp":"#7788ff","m_shield":"#7788ff"}
    belly=0
    for i,(k,t) in enumerate(mods):
        x0=i*seg
        for y in range(-6,7): px[(x0,y)]=hull[1]
        if k in("m_crew","m_passenger","m_envoy"):
            for q in (2,4): px[(x0+q,-4)]=TINT[k]; px[(x0+q,3)]=TINT[k]
        elif k=="m_cargo":
            for c in range(t):
                rect(px,x0+1,8+c*5,6,5,"#86672c"); frame_rect(px,x0+1,8+c*5,6,5,"#3a2a12"); px[(x0+3,10+c*5)]="#d6b473"; px[(x0+4,10+c*5)]="#d6b473"
        else:
            rect(px,x0+2,-5,4,3,TINT[k]); rect(px,x0+2,3,4,2,TINT[k])
    # engine at the back
    rect(px,-3,-5,3,11,hull[1]); 
    for y in (-3,0,3): px[(-4,y)]="#ffcc33"; px[(-5,y)]="#ff9900"; px[(-6,y)]="#b2440f"
    if any(k in("m_jump","m_warp") for k,_ in mods):
        c="#cc88ff" if any(k=="m_jump" for k,_ in mods) else "#7788ff"
        for a in range(0,360,10): px[(2+round(2*math.cos(math.radians(a))),round(11*math.sin(math.radians(a))))]=c
    if "t_mining" in names:
        for x in range(Lb+nose,Lb+nose+5): px[(x,2)]=hull[3]
        px[(Lb+nose+5,2)]="#ffcc33"; px[(Lb+nose+6,2)]="#fff2b0"
    if "t_siphon" in names:
        for i in range(5): px[(Lb+6+i,8+i//2)]="#57e0d8"; px[(Lb+6+i,9+i//2)]="#57e0d8"
    if "t_surveyor" in names:
        for y in range(-10,-7): px[(Lb-4,y)]=hull[1]
        for a in range(180,361,15): px[(Lb-4+round(4*math.cos(math.radians(a))),-11+round(3*math.sin(math.radians(a))))]="#a9b4ff"
    if "t_sensor" in names:
        for y in range(-14,-7): px[(8,y)]="#cc88ff"
        px[(8,-15)]="#f5f6fa"; px[(7,-12)]="#cc88ff"; px[(9,-12)]="#cc88ff"
    for wk in ("t_turret","t_laser","t_missile"):
        if wk in names:
            rect(px,Lb//2,-10,4,3,hull[1]); 
            for x in range(Lb//2+4,Lb//2+9): px[(x,-9)]=hull[3]
            px[(Lb//2+9,-9)]="#dd4444"
    if any(k=="m_shield" for k,_ in mods):
        for a in range(-60,61,5): px[(Lb+nose-8+round(14*math.cos(math.radians(a))),round(16*math.sin(math.radians(a))))]=("#7788ff",.6)
    return px
# ---------- frames, second pass: more distinct silhouettes
def frame2(f,name="RADOMSKY-1"):
    px=S.ship(f,name); L,W=FR[f][0],FR[f][1]; hull,acc=livery(name); w=round(W)
    if f=="DESTROYER":
        for r in range(0,4): px.pop((0,r),None)
        for r in range(-2,1): px[(-1,r)]=hull[3]; px[(1,r)]=hull[3]
    if f=="CARRIER":
        for r in range(3,L-3): px[(0,r)]="#05060a" if r%4 else hull[1]
        rect(px,w+1,8,2,5,hull[3]); px[(w+1,9)]="#9fe8ff"
    if f=="EXPLORER":
        for a in range(0,360,12): px[(round((W+3)*math.cos(math.radians(a))),L//2+round((W+3)*.9*math.sin(math.radians(a))))]=acc
    if f=="RACER":
        for r in range(-3,0): px[(0,r)]=hull[4]
    if f=="DRONE":
        for sx in (-1,1):
            for i in range(1,3): px[(sx*(w+i),1+i)]=hull[3]; px[(sx*(w+i),L-2-i)]=hull[3]
    if f=="HEAVY_FREIGHTER":
        for sx in (-1,1):
            for r0 in (5,10): rect(px,sx*(w+1) if sx>0 else -(w+2),r0,2,3,"#86672c")
    if f=="BULK_FREIGHTER":
        for r in range(5,L-2): px[(0,r)]=hull[1]
        for sx in (-1,1):
            for r in range(6,L-3,3): px[(sx*3,r)]="#d6b473"
    if f=="INTERCEPTOR":
        for sx in (-1,1): px[(sx*(w+1),L-1)]=acc; px[(sx*(w+2),L)]=acc
    if f=="CRUISER":
        for sx in (-1,1): rect(px,sx*(w+1) if sx>0 else -(w+2),8,2,4,hull[2]); px[(sx*(w+2),7)]="#dd4444"
    if f=="MINER":
        for sx in (-1,1): px[(sx*2,-2)]="#ffcc33"
    if f=="PROBE":
        for r in range(-2,0): px[(0,r)]=hull[4]
    if f=="FIGHTER":
        for sx in (-1,1):
            for r in range(L,L+2): px[(sx*2,r)]=hull[2]
    if f=="LIGHT_FREIGHTER":
        for sx in (-1,1): rect(px,sx*(w+1) if sx>0 else -(w+2),7,2,4,"#86672c")
    if f=="SHUTTLE":
        for sx in (-1,1): px[(sx*w,0)]=None; px.pop((sx*w,0),None); px[(sx*(w+1),L-2)]=hull[2]
    return px
CMD,HAUL=S.CMD,S.HAUL
S.strip('frames2',[frame2(f) for f in FR],24,8)
S.strip('v_a',[S.ship("FRIGATE","RADOMSKY-1",3,CMD),S.ship("FRIGATE","RADOMSKY-2",3,HAUL)],96,2)
S.strip('v_b',[blueprint("RADOMSKY-1",CMD),blueprint("RADOMSKY-2",HAUL)],96,2)
S.strip('v_c',[side("RADOMSKY-1",CMD),side("RADOMSKY-2",HAUL)],96,2)
S.strip('v_d',[assembled("RADOMSKY-1",CMD),assembled("RADOMSKY-2",HAUL)],96,2)
print("ok")
