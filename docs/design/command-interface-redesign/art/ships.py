import math, zlib, json
import os as _os; _os.chdir(_os.path.dirname(_os.path.abspath(__file__))); _os.makedirs('ships', exist_ok=True)  # writes its SVG sheets into ships/ next to this file
HULLS=[["#1c2128","#39424c","#5f6b78","#8996a4","#b9c4cf"],["#231f1c","#453d36","#6e6257","#978979","#c4b6a4"],["#15181f","#2b3140","#47506a","#6a7590","#99a3bb"]]
ACC=["#ff9900","#ffbb88","#cc88ff","#7788ff","#33cc99","#ffcc33","#ff9966","#dd4444"]
FR={ # L, W, nose, tail, wings(span,pos,chord) or None, engines, extra
"PROBE":(7,1.2,.5,.2,(2,.35,2),1,"panel"),"DRONE":(8,2,.35,.2,None,1,"prong"),"INTERCEPTOR":(12,1.8,.6,.2,(4,.45,5),2,""),"RACER":(13,1.4,.7,.15,(3,.6,4),2,""),
"FIGHTER":(12,2.4,.5,.2,(4,.35,6),2,""),"FRIGATE":(15,3.4,.4,.2,(2,.55,5),2,""),"SHUTTLE":(10,3,.3,.15,None,2,"box"),"EXPLORER":(14,2.8,.5,.2,(3,.4,4),2,"dish"),
"MINER":(13,3.4,.22,.2,None,2,"arms"),"LIGHT_FREIGHTER":(15,4,.28,.15,None,2,"bands"),"HEAVY_FREIGHTER":(18,5,.24,.12,None,3,"bands"),"TRANSPORT":(16,4,.35,.15,None,2,"windows"),
"DESTROYER":(18,3.8,.55,.2,(3,.4,7),3,""),"CRUISER":(20,4.8,.5,.18,(3,.38,8),4,""),"CARRIER":(22,6,.3,.12,None,4,"deck"),"BULK_FREIGHTER":(22,6.4,.2,.1,None,4,"bands")}
def h32(s): return zlib.crc32(s.encode())
def ship(frame,name,k=1,mods=()):
    L,W,nose,tail,wings,eng,extra=FR[frame]; L=round(L*k); W=W*k
    hv=h32(name); hull=HULLS[hv%3]; acc=ACC[(hv>>3)%len(ACC)]
    px={}
    def hw(r):
        t=r/(L-1)
        if t<nose: w=max(.5*k,W*(t/nose)**.75)
        elif t>1-tail: w=W*(1-.3*(t-(1-tail))/tail)
        else: w=W
        return w
    for r in range(L):
        w=hw(r); wi=int(round(w))
        ext=0
        if wings:
            span,pos,chord=wings; y0=round(pos*L); c=round(chord*k)
            if y0<=r<y0+c: ext=round(span*k*((r-y0+1)/c))
        for x in range(-wi-ext,wi+ext+1):
            edge=abs(x)==wi+ext or r==0 or r==L-1
            if abs(x)>wi: col=hull[1] if edge else hull[2]
            else: col=hull[0] if edge else (hull[4] if x<-wi*.3 else hull[2] if x>wi*.3 else hull[3])
            px[(x,r)]=col
    # spine accent stripe + cockpit
    for r in range(round(L*nose),round(L*(1-tail))):
        if r%max(2,round(3*k))==0 or k==1 and r in (round(L*.5),): px[(0,r)]=acc
    cr=max(1,round(L*nose*.55))
    for dr in range(max(1,round(k))):
        for dx in range(-max(0,round(k)-1),max(0,round(k)-1)+1):
            if (dx,cr+dr) in px: px[(dx,cr+dr)]="#9fe8ff"
    # accent wing tips / side stripes
    for (x,r),c in list(px.items()):
        if wings and abs(x)>=int(round(hw(r)))+round(wings[0]*k)-max(0,round(k)-1) and c!=hull[0]: px[(x,r)]=acc
    if extra=="bands":
        for r in range(round(L*.35),round(L*.9),max(2,round(3*k))):
            for x in range(-int(round(hw(r)))+1,int(round(hw(r)))): px[(x,r)]=hull[1]
    if extra=="deck":
        for r in range(round(L*.2),round(L*.9)):
            px[(-1*max(1,round(k)),r)]=acc if r%2==0 else hull[1]
    if extra=="windows":
        for r in range(round(L*.4),round(L*.85),max(2,round(2*k))):
            for sx in (-1,1): px[(sx*max(1,int(round(hw(r)))-max(1,round(k))),r)]="#ffe9a8"
    if extra=="panel":
        y0=round(L*.35)
        for r in range(y0,y0+max(2,round(2*k))):
            for x in list(range(-round(4*k),-round(1*k)))+list(range(round(1*k)+1,round(4*k)+1)): px[(x,r)]="#3d6fb0" if (x+r)%2 else "#28508a"
    if extra in("prong","arms"):
        for sx in (-1,1):
            for r in range(-max(1,round(1.5*k)),1): px[(sx*max(1,round(W*.6)),r)]=hull[3]
    if extra=="dish":
        cx=round(W)+round(1*k); cy=round(L*.3)
        for a in range(0,360,20):
            px[(cx+round(1.6*k*math.cos(math.radians(a))),cy+round(1.6*k*math.sin(math.radians(a))))]=hull[4]
    if extra=="box":
        for r in range(1,L-1): px[(0,r)]=px.get((0,r),hull[3])
    # ---- modules and mounts change the picture
    M=" ".join(mods)
    if "MINING_LASER" in M:
        n=round((2+M.count("MINING_LASER_II")+2*M.count("MINING_LASER_III"))*k)
        for r in range(-n,0): px[(0,r)]=hull[3]
        px[(0,-n)]="#ffcc33"; px[(0,-n-1)]="#fff2b0"
    if "GAS_SIPHON" in M:
        for sx in (-1,1):
            for i in range(round(2*k)): px[(sx*(round(W*.5)+i),-1-i//2)]="#57e0d8"
    if "SURVEYOR" in M:
        cx=-(round(W)+round(1.5*k)); cy=round(L*.28)
        for a in range(0,360,15): px[(cx+round(1.8*k*math.cos(math.radians(a))),cy+round(1.8*k*math.sin(math.radians(a))))]="#a9b4ff"
        px[(cx,cy)]="#f5f6fa"
    if "SENSOR_ARRAY" in M:
        x0=round(W)+1
        for i in range(round(3*k)): px[(x0+i,round(L*.5)-i)]="#cc88ff"
        px[(x0+round(3*k),round(L*.5)-round(3*k))]="#f5f6fa"
    import re
    nc=sum({'I':1,'II':2,'III':3}[t] for t in re.findall(r'CARGO_HOLD_(III|II|I)\b',M))
    for i in range(min(nc,5)):
        r0=round(L*.42)+i*round(2.6*k)
        for sx in (-1,1):
            for r in range(r0,r0+max(1,round(2*k))):
                w=int(round(hw(min(r,L-1))))
                for x in range(w+1,w+1+max(1,round(1.6*k))): px[(sx*x,r)]="#86672c" if (x+r)%3 else "#d6b473"
    if "PROCESSOR" in M or "REFINERY" in M:
        for sx,c in ((-1,"#ff9966"),(1,"#57e0d8" if "GAS_PROCESSOR" in M else "#ff9966")):
            for r in range(round(L*.3),round(L*.3)+round(2*k)): px[(sx*max(1,round(W*.5)),r)]=c
    if "QUARTERS" in M or "CABIN" in M:
        for r in range(round(L*.62),round(L*.8),max(2,round(1.5*k))):
            for sx in (-1,1): px[(sx*max(1,round(W*.45)),r)]="#ffe9a8"
    if "JUMP_DRIVE" in M or "WARP_DRIVE" in M:
        c="#cc88ff" if "JUMP" in M else "#7788ff"; rr=W+1.2*k; cy=L-1-round(1.5*k)
        for a in list(range(20,160,8))+list(range(200,340,8)):
            px[(round(rr*math.cos(math.radians(a))),cy+round(rr*.5*math.sin(math.radians(a))))]=c
    if "TURRET" in M or "CANNON" in M or "MISSILE" in M:
        for sx in (-1,1):
            x=sx*(round(W)+ (round(wings[0]*k) if wings else 0)); 
            for r in range(round(L*.45)-round(2*k),round(L*.45)): px[(x,r)]=hull[3]
            px[(x,round(L*.45)-round(2*k)-1)]="#dd4444"
    # engines
    for i in range(eng):
        ex=round((i-(eng-1)/2)*max(2,W*1.1/max(1,eng-1)) ) if eng>1 else 0
        for d in range(max(1,round(k))):
            px[(ex,L+d)]="#ffcc33" if d==0 else "#ff9900"
    if "SHIELD" in M:
        rr=max(L*.62,W+3*k)
        for a in range(0,360,6):
            p=(round(rr*.8*math.cos(math.radians(a))),round(L/2+rr*math.sin(math.radians(a))))
            if p not in px: px[p]=("#7788ff",.55)
    return px
def cell(px,G,ox,oy):
    xs=[p[0] for p in px]; ys=[p[1] for p in px]
    dx=ox+(G-(max(xs)-min(xs)+1))//2-min(xs); dy=oy+(G-(max(ys)-min(ys)+1))//2-min(ys)
    out=''
    for (x,y),c in px.items():
        col,op=(c if isinstance(c,tuple) else (c,1))
        out+=f'<rect x="{x+dx}" y="{y+dy}" width="1" height="1" fill="{col}"'+(f' fill-opacity="{op}"' if op!=1 else '')+'/>'
    return out
def strip(name,cells,G,cols):
    rows=math.ceil(len(cells)/cols); body=''.join(cell(px,G,(i%cols)*G,(i//cols)*G) for i,px in enumerate(cells))
    open(f'ships/{name}.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cols*G} {rows*G}" shape-rendering="crispEdges">{body}</svg>')
strip('frames',[ship(f,"RADOMSKY-1") for f in FR],24,8)
NAMES=["RADOMSKY-1","RADOMSKY-2","RADOMSKY-3","RADOMSKY-7","RADOMSKY-12","RADOMSKY-41"]
strip('names',[ship("FRIGATE",n) for n in NAMES],24,6)
CMD=("MOUNT_SENSOR_ARRAY_II","MOUNT_GAS_SIPHON_II","MOUNT_MINING_LASER_II","MOUNT_SURVEYOR_II","MODULE_MINERAL_PROCESSOR_I","MODULE_GAS_PROCESSOR_I","MODULE_CREW_QUARTERS_I","MODULE_CARGO_HOLD_II")
HAUL=("MODULE_CARGO_HOLD_III","MODULE_CARGO_HOLD_III","MODULE_CREW_QUARTERS_I","MODULE_JUMP_DRIVE_I")
WAR=("MOUNT_TURRET_I","MOUNT_LASER_CANNON_I","MODULE_SHIELD_GENERATOR_I","MODULE_CREW_QUARTERS_I","MODULE_WARP_DRIVE_I")
strip('big',[ship("FRIGATE","RADOMSKY-1",3,()),ship("FRIGATE","RADOMSKY-1",3,CMD),ship("FRIGATE","RADOMSKY-2",3,HAUL),ship("FRIGATE","RADOMSKY-7",3,WAR)],80,4)
G={"m_cargo":"xxxxxxx/x.....x/x.ooo.x/x.ooo.x/x.ooo.x/x.....x/xxxxxxx","m_crew":"..xxx../.xxxxx./.xoxox./.xxxxx./.xoxox./.xxxxx./.......","m_envoy":"...o.../..ooo../.xxxxx./.xoxox./.xxxxx./.xxoxx./.......","m_passenger":"......./xxxxxxx/xoxoxox/xxxxxxx/xxxxxxx/.x...x./.......",
"m_mineral":"x.x.x.x/.xxxxx./..xxx../...x.../..ooo../.ooooo./.......","m_gas":"..ooo../.o...o./.o...o./..ooo../...x.../.xxxxx./.xxxxx.","m_micro":"..x..../..x..../.xxx.../.xox.../xxxxx../xooox../xxxxx..","m_ore":"..x.x../..x.x../.xxxxx./.xooox./.xooox./xxxxxxx/.......",
"m_fuel":"..xxx../.x...x./.x.o.x./.x.o.x./.xooox./.xxxxx./.......","m_lab":"..xxx../...x.../...x.../..xox../.xooox./.xxxxx./.......","m_jump":"..xxx../.x...x./x..o..x/x.ooo.x/x..o..x/.x...x./..xxx..","m_warp":"x.....x/.x...x./..xox../..ooo../..xox../.x...x./x.....x","m_shield":".xxxxx./x.....x/x..o..x/x.ooo.x/.x.o.x./..x.x../...x...",
"t_siphon":"x.....x/x.....x/.x...x./..xxx../...o.../...o.../...o...","t_surveyor":".xxxxx./x.....x/x..o..x/x.....x/.xxxxx./...x.../..xxx..","t_sensor":"o.....o/.o...o./..o.o../...x.../...x.../..xxx../.xxxxx.","t_mining":"...o.../...o.../...o.../..xxx../..xxx../.xxxxx./.x...x.",
"t_laser":"...o.../......./...o.../...x.../..xxx../.xxxxx./.xxxxx.","t_missile":"...o.../..ooo../..xxx../..xxx../.xxxxx./.x.x.x./.......","t_turret":"..x.x../..x.x../..x.x../.xxxxx./xxoooxx/xxxxxxx/.......",
"e_impulse":"..xxx../..xxx../.xxxxx./.xxxxx./..o.o../...o.../.......","e_ion":"..xxx../.xxxxx./.xxxxx./..ooo../.o.o.o./..o.o../...o...","e_hyper":".xxxxx./xxxxxxx/xxxxxxx/.ooooo./o.o.o.o/.o.o.o./o.o.o.o",
"r_solar":"xxx.xxx/xox.xox/xxx.xxx/...x.../xxx.xxx/xox.xox/xxx.xxx","r_fusion":"..xxx../.x.o.x./x.ooo.x/xooooox/x.ooo.x/.x.o.x./..xxx..","r_fission":"...o.../..o.o../.o.x.o./o.xxx.o/.o.x.o./..o.o../...o...","r_chemical":"..xxx../...x.../..xxx../.x.o.x./.xooox./.xooox./..xxx..","r_antimatter":"x.....x/.x...x./..o.o../...o.../..o.o../.x...x./x.....x"}
CC={"m":"#ffbb88","t":"#7788ff","e":"#ff9900","r":"#cc88ff"}
body='';names=list(G)
for i,n in enumerate(names):
    for y,row in enumerate(G[n].split('/')):
        assert len(row)==7,(n,row)
        for x,ch in enumerate(row):
            if ch!='.': body+=f'<rect x="{i*9+1+x}" y="{1+y}" width="1" height="1" fill="{CC[n[0]] if ch=="x" else "#fff2b0"}"/>'
open('ships/icons.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {len(names)*9} 9" shape-rendering="crispEdges">{body}</svg>')
for n in names:
    b=''.join(f'<rect x="{1+x}" y="{1+y}" width="1" height="1" fill="{CC[n[0]] if ch=="x" else "#fff2b0"}"/>' for y,row in enumerate(G[n].split('/')) for x,ch in enumerate(row) if ch!='.')
    open(f'ships/{n}.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9" shape-rendering="crispEdges">{b}</svg>')
json.dump(names,open('ships/icons.json','w')); print(len(names), list(FR))
