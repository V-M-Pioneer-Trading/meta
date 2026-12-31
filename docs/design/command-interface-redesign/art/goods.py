# Goods sprites, 12x12. One per trade good that is not a ship part. '.' empty, k outline, a main, b shade, c light,
# h white highlight, x second colour, y third colour, g glow.
import json, colorsys
def ramp(hexc):
    r,g,b=[int(hexc[i:i+2],16)/255 for i in (1,3,5)]; h,l,s=colorsys.rgb_to_hls(r,g,b)
    f=lambda l2,s2=s:'#%02x%02x%02x'%tuple(round(v*255) for v in colorsys.hls_to_rgb(h,max(0,min(1,l2)),max(0,min(1,s2))))
    return {'a':hexc,'b':f(l*.62),'c':f(min(.92,l*1.32+.06),s*.9)}
S={}
S['rock1']="............/....kkkk..../...kaaaak.../..kaaxcaak../.kaaaaaxabk./.kaxcaaabbk./.kaaaaxcbbk./.kabaaaabbk./..kbbaxbbk../...kbbbbk.../....kkkk..../............"
S['rock2']="............/.....kk...../....kcak.kk./..kkaaaakak./.kaaxcaaaak./.kaaaaaxabk./kaaxcaaabbk./kabaaxcabbk./.kbbaaabbk../..kkbbbkk.../....kkk...../............"
S['rock3']="............/............/...kkkkk..../..kcaaaakk../.kcaxcaaaak./kaaaaaaxcak./kaaxcaaaabbk/kabaaaxcabbk/.kbbaaaabbk./..kkbbbbkk../....kkkk..../............"
S['ingot']="............/............/....kkkkk.../...kcccak.../..kaaaaabk../..kkkkkkkk../.kccak.kccak/kaaabkkaaabk/kbbbbkkbbbbk/kkkkkkkkkkkk/............/............"
S['ingot2']="............/............/............/..kkkkkkkk../.kcccccccak./kcaaaaaaaabk/kaaaaaaaabbk/kbbbbbbbbbbk/kkkkkkkkkkkk/............/............/............"
S['rods']="............/..kk..kk..kk/.kgak.gak.ga/.kaak.aak.aa/.kaak.aak.aa/.kxxk.xxk.xx/.kaak.aak.aa/.kaak.aak.aa/.kabk.abk.ab/.kbbk.bbk.bb/..kk..kk..kk/............"
S['hex']="............/....kkkk..../..kkccaakk../.kccaaaaabk./.kcaaggaabk./.kaagggaabk./.kaagggabbk./.kaaaggabbk./.kbaaaabbbk./..kkbbbbkk../....kkkk..../............"
S['gems']="............/....kkkk..../...kchcak.../..kcaaaabk../...kaabbk.../.kkkkabkkkk./kxhxkkkkyhyk/kxxxxkkyyyyk/.kxxk..kyyk./..kk....kk../............/............"
S['sand']="............/............/............/.....kk...../....kcak..../...kcaaak.../..kcaaxaak../.kcaaaaaabk./kaaxaaaxaabk/kbbbbbbbbbbk/.kkkkkkkkkk./............"
S['shards']="............/.....k....../....kck...../....kcak.k../.k..kcakkck./kck.kaakcak./kcakkaakaak./kaakkabkaak./kabkkabkabk./kbbkkbbkbbk./.kkkkkkkkk../............"
S['diamond']="............/............/..kkkkkkkk../.kchcccaabk./kchcaaaaaabk/.kcaaaaaabk./..kcaaaabk../...kcaabk.../....kabk..../.....kk...../............/............"
S['iceblock']="............/............/..kkkkkkkk../.kchhcccak../kcccccaaakk./kchaaaaaakbk/kcaaaaaaakbk/kcaaaaaaakbk/kaaaaaaaakbk/kkkkkkkkkkk./............/............"
S['icecube']="............/....kk....../...kxxk...../...kxxk...../....kk....../..kkkkkkkk../.kchccaaabk./.kcaaaaaabk./.kcaaaaaabk./.kaaaaaabbk./..kkkkkkkk../............"
S['tank']="............/....kkkk..../...kxxxxk.../..kkkkkkkk../..kchaaabk../..kcaaaabk../..kcyyyybk../..kcaaaabk../..kcaaaabk../..kaaaabbk../..kkkkkkkk../............"
S['tank2']="............/............/.kkkkkkkkkk./kchcaaaaaabk/kcaayaayaabk/kcaayaayaabk/kaaayaayabbk/kbbbbbbbbbbk/.kkkkkkkkkk./..kk....kk../............/............"
S['barrel']="............/...kkkkkk.../..kccccaak../..kkkkkkkk../..kcaaaabk../..kxxxxxxk../..kcaaaabk../..kcaaaabk../..kxxxxxxk../..kaaaabbk../...kkkkkk.../............"
S['canister']="............/....kkk...../...kxxxk.kk./..kkkkkkkak./..kchaaaabk./..kcaayaabk./..kcayyyabk./..kcaayaabk./..kcaaaaabk./..kaaaabbbk./..kkkkkkkkk./............"
S['sphere']="............/....kkkk..../..kkccaakk../.kchaaaaabk./.kcaagggabk./kcaaggggaabk/kcaaggggaabk/.kaaaggaabk./.kbaaaaabbk./..kkbbbbkk../....kkkk..../............"
S['swirl']="............/....kkkk..../..kkaaaakk../.kaakkkkaak./.kakccckkak./kakckkkckkak/kakckgkckak./kakckkcckak./.kakcccckak./.kaakkkkaak./..kkaaaakk../....kkkk...."
S['beams']="............/.kkkkkkkkkk./.kccccccaak./.kkkkaakkkk./....kaak..../....kaak..../....kaak..../....kaak..../.kkkkaakkkk./.kaaaaaabbk./.kkkkkkkkkk./............"
S['pellets']="............/............/....kkkk..../...kcaabk.../...kaabbk.../.kkkkkkkkkk./kxxxxkkyyyyk/kxxxxkkyyyyk/kxxxxkkyyyyk/.kkkk..kkkk./............/............"
S['sack']="............/....kkkk..../...kxxxxk.../....kaak..../...kcaaak.../..kcaaaaak../.kcaayyaabk./.kcaayyaabk./.kaaaaaabbk./.kbaaaabbbk./..kkkkkkkk../............"
S['roll']="............/............/..kkkkkkkkk./.kcckccccak./kcaakaaaaabk/kcxakaxaxabk/kcaakaaaaabk/kabbkaxaxabk/.kbbkaaaabbk/..kkkkkkkkk./............/............"
S['gear']="............/....kkkk..../.kk.kaak.kk./.kakkaakkak./..kaaaaaak../kkaakkkkaakk/kaaakhhkaabk/kkaakkkkabkk/..kaaaabbk../.kakkabkkbk./.kk.kbbk.kk./....kkkk...."
S['toolbox']="............/............/....kkkk..../...kk..kk.../.kkkkkkkkkk./kcccccccaabk/kcaaaxxaaabk/kaaaaxxaabbk/kaaaaaaaabbk/kbbbbbbbbbbk/.kkkkkkkkkk./............"
S['plates']="............/............/...kkkkkkkk./..kccccccak./.kkkkkkkkbk./.kccccccakk./kkkkkkkkbk../kccccccakk../kaaaaaabk.../kkkkkkkkk.../............/............"
S['wrench']="............/..kkkkkk..../.kccaaaak.../.kaaaaaak.../..kkaakk..../...kaak.kkk./...kaakkxxxk/...kaakxxhxk/..kkaakkxxxk/.kaaaaak.kk./.kkkkkkk..../............"
S['helix']="............/..kk....kk../.kaak..kxxk./..kaakkxxk../...kaxxak.../...kxaaxk.../..kxxkkaak../.kxxk..kaak./..kxxkkaak../...kxaaxk.../...kaxxak.../..kaak.kxxk."
S['leafhex']="............/....kkkk..../..kkxxxxkk../.kxxkkkkxxk./.kxkcaakkxk./.kxkaackkxk./.kxkaaakkxk./.kxkkaakxxk./.kxxkkkkxxk./..kkxxxxkk../....kkkk..../............"
S['bomb']="............/.......kgk../......kkgk../.....kxk..../...kkkkkk.../..kchaaaak../.kchaaaaabk./.kcaaaaaabk./.kaaaaaabbk./..kaaaabbk../...kkkkkk.../............"
S['flask']="............/....kkkk..../....khck..../....kcak..../....kcak..../...kcaaak.../..kcaaaaak../.kcxxxxxxbk./.kxxxgxxxbk./.kxxxxxxbbk./..kkkkkkkk../............"
S['bullets']="............/.kk..kk..kk./kxxkkxxkkxxk/kxxkkxxkkxxk/kcakkcakkcak/kcakkcakkcak/kaakkaakkaak/kaakkaakkaak/kabkkabkkabk/kbbkkbbkkbbk/kkkkkkkkkkkk/............"
S['can']="............/............/..kkkkkkkk../.kccccccaak./.kkkkkkkkkk./.kcaaaaaabk./.kxxxxxxxxk./.kxxhxxxxxk./.kcaaaaaabk./.kkkkkkkkkk./............/............"
S['wheat']=".....kk...../....kcak..../...kakkak.../..kcakkaak../...kakkak.../..kcakkaak../...kakkak.../....kaak..../.kk..kxk.kk./kxxk.kxkkxxk/.kxxkkxkxxk./..kkxxxxkk.."
S['shirt']="............/..kkk..kkk../.kcaakkaaak./kcaaaaaaaabk/kaakaaaakabk/.kkkcaaakkk./...kcaaak.../...kcaaak.../...kaaabk.../...kaabbk.../...kkkkkk.../............"
S['ring']="............/.....kk...../....kxxk..../....kxhk..../...kkkkkk.../..kcak.kabk./.kcak...kabk/.kak.....kbk/.kaak...kabk/..kaakkkabk./...kkbbbkk../.....kkk...."
S['medkit']="............/............/....kkkk..../.kkkk..kkkk./kcccccccaabk/kcaaaxxaaabk/kcaaxxxxaabk/kaaaaxxaabbk/kaaaaaaaabbk/kbbbbbbbbbbk/.kkkkkkkkkk./............"
S['pill']="............/............/......kkkk../.....kxxxxk./....kxxhxxk./...kaxxxxk../..kaaaxxk.../.kcaaaak..../.kcaaak...../.kaaak....../..kkk......./............"
S['bottle']="............/....kkkk..../....kxxk..../...kkkkkk.../...kchaak.../...kcaaak.../...kyyyyk.../...kyhyyk.../...kcaaak.../...kaaabk.../...kkkkkk.../............"
S['syringe']="............/....kkkk..../....kxxk..../...kkkkkk.../...kchaak.../...kcxaak.../...kcaxak.../...kcxaak.../...kcaxak.../...kaaabk.../....kkkk..../............"
S['virus']="............/..k..kk..k../...kkaakk.../.k.kaaaak.k./..kaaxaaak../.kaaaaaxaak./.kaxaaaaaak./..kaaaxaak../.k.kaaaak.k./...kkaakk.../..k..kk..k../............"
S['pistol']="............/............/.kkkkkkkkk../kcaaaaaaaak./kaaaaaaaabk./.kkkkaakkk../....kaakxk../....kaakk.../....kaak..../....kabk..../....kkkk..../............"
S['rifle']="............/............/..........k./.kk.....kkak/kaakkkkkaak./kaaaaaaaak../.kkaakkakk../..kaak.kk.../..kabk....../..kkk......./............/............"
S['laser']="............/............/............/.kkkkkkkkk.g/kcaaaaaaaakg/kaxxaaaaaak./.kkaakkkkk../..kaak....../..kabk....../..kkk......./............/............"
S['helmet']="............/............/...kkkkkk.../..kccaaaak../.kcaaaaaabk./.kcaaaaaabk./kkkkkkkaabk./kxxhxxkaabk./kkkkkkkabbk./.k....kbbk../......kkk.../............"
S['pcb']="............/............/.kkkkkkkkkk./kaaaaaaaaaak/kaxxakkaayak/kaxxakkaaaak/kaaaaaayayak/kayakkkaaaak/kaaakxkayaak/kaaaaaaaaaak/.kkkkkkkkkk./............"
S['chip']="............/..k.k.k.k.../.kkkkkkkkk../kkaaaaaaakk./.kaaaaaaak../kkaaxxxaakk./.kaaxhxaak../kkaaxxxaakk./.kaaaaaaak../kkaaaaaaakk./.kkkkkkkkk../..k.k.k.k..."
S['chip2']="............/..k.k.k.k.../.kkkkkkkkk../kkaxaaaxakk./.kaaxaxaak../kkaaaxaaakk./.kaxxgxxak../kkaaaxaaakk./.kaaxaxaak../kkaxaaaxakk./.kkkkkkkkk../..k.k.k.k..."
S['chip3']="............/..k.k.k.k.../.kkkkkkkkk../kkaaaaaaakk./.kaaxxxaak../kkaxxgxxakk./.kaxgxgxak../kkaxxgxxakk./.kaaxxxaak../kkaaaaaaakk./.kkkkkkkkk../..k.k.k.k..."
S['rack']="............/..kkkkkkkk../..kaaaaaak../..kxgxxxxk../..kaaaaaak../..kxxgxxxk../..kaaaaaak../..kxxxxgxk../..kaaaaaak../..kxgxxxxk../..kkkkkkkk../............"
S['prism']="............/.....kk...../....kcak..../...kcaaak.../..kcaaaaak../.kcaaaaaaak./.kkkkkkkkkk./...g..x..y../..g...x...y./.g....x....y/............/............"
S['eye']="............/............/...kkkkkk.../..kccccaak../.kcakkkkaak./kcakxxxxkabk/kcakxghxkabk/.kakxxxxkbk./..kkkkkkkk../...kbbbbk.../....kkkk..../............"
S['swarm']="............/..kk....kk../.kcak..kcak./kkaakkkkaakk/.kggk..kggk./k.kk.kk.kk.k/............/.....kk...../....kcak..../...kkaakk.../....kggk..../...k.kk.k..."
S['drone']="kkk......kkk/kcak....kcak/.kkak..kakk./...kakkak.../...kaaaak.../...kaxhak.../...kaaaak.../...kakkak.../.kkak..kakk./kaak....kaak/kkk......kkk/............"
S['qring']="............/...kkkkkk.../..kaaaaaak../.kaakkkkaak./kaak.kk.kaak/kak.kggk.kak/kak.kggk.kak/kaak.kk.kaak/.kaakkkkabk./..kaaaabbk../...kkkkkk.../............"
S['qdrive']="............/....kkkk..../...kcaaak.../..kcaaaaak../.kxxxxxxxxk./.kcaaaaaabk./.kcaaaaaabk./.kxxxxxxxxk./..kaaaabbk../..kkgkkgkk../...kg..gk.../....g..g...."
S['emitter']="............/.g...kk...g./..g.kcak.g../.g.kcaaak.g./...kaaaak.../....kaak..../....kxxk..../...kaaaak.../..kcaaaaak../.kaaaaaabbk./.kkkkkkkkkk./............"
S['core']="............/..kkkkkkkk../.kaaaaaaaak./.kakkkkkkak./.kakcggckak./.kakgggggak./.kakgggggak./.kakcggckak./.kakkkkkkak./.kbbbbbbbbk./..kkkkkkkk../............"
S['salvage']="............/....kkk...../...kcaak..../..kcaaaak.../..kaakkak.g./.kcaak.k.g../.kaaak....../.kaakk.kk.../.kaak.kcak../.kabkkaabk../..kbbbbbk.../...kkkkk...."
S['obelisk']="............/.....kk...../....kcak..../....kaak..../...kcaaak.../...kaxxak.../...kaaaak.../...kaxaak.../..kcaaaabk../..kaaxaabk../.kkkkkkkkkk./............"
S['blob']="............/............/...kkk..kk../..kaaakkaak./.kaxaaaaxak./.kaaaaaaaak./kaaaakkaaabk/kaaakxxkaabk/.kaaakkabbk./.kkbbbbbkk../...kkkkk..../............"
S['plantjar']="............/....kk.kk.../...kxxkxxk../....kxxxk.../.....kxk..../...kkkkkk.../..kch.x.ak../..kc.xx.ak../..kcyyyyak../..kayyyybk../..kkkkkkkk../............"
S['vase']="............/....kkkk..../...kccaak.../....kaak..../...kcaaak.../..kcaaaaak../.kcaxxxxabk./.kaaaaaabbk./..kaxxxabk../...kaabbk.../...kkkkkk.../............"
S['pistol_b']="............/............/kkkkkkkkk.../kccaaaaaak../kaaaxxaaak../.kkkxxakkk../...kaaak..../...kaabk..../..kaabk...../..kabbk...../..kkkk....../............"
S['rifle_b']="............/............/..........k./kk..kkkkkkak/kakkaaaaaak./kaaaaaaxakk./kakkaakkak../kk.kaak.kk../...kabk...../...kbbk...../...kkk....../............"
S['laser_b']="............/............/............/.kkkkkkkkk../kcaaaaaaaakg/kaggaaaakkgg/kakkaakkk..g/kk.kaak...../...kabk...../...kkk....../............/............"
S['helmet_b']="............/..kk....kk../.kaak..kaak./.kaaakkaaak./.kcaaaaaaak./.kcaxxxxaak./.kcaaaaaabk./.kcaxxxxabk./.kaaaaaabbk./.kaaaaabbbk./..kkkkkkkk../............"
S['bullets_b']="............/..k..k..k.../.kxk.kxk.kxk/.kxk.kxk.kxk/kkkkkkkkkkkk/kccccccccaak/kaaaaaaaaabk/kaxxaaaxxabk/kaaaaaaaabbk/kbbbbbbbbbbk/kkkkkkkkkkkk/............"
S['bomb_b']=".......kg.../......kk.g../.....kk...../.kkk.kkk.kkk/kcakkcakkcak/kaakkaakkaak/kxxxxxxxxxxk/kaakkaakkaak/kaakkaakkaak/kabkkabkkabk/.kkk.kkk.kkk/............"
S['stick']=".........g../........kg.g/.......kk.../.....kkkak../....kcaaak../...kcaxaak../..kcaxaak.../.kcaxaak..../.kaaaak...../.kabbk....../..kkk......./............"
G=[ # symbol, shape, main, x, y
 ('IRON_ORE','rock1','#6f6a66','#b8643c',''),('COPPER_ORE','rock2','#6f6a66','#e08a4a',''),('ALUMINUM_ORE','rock3','#77736f','#c9d3dc',''),('SILVER_ORE','rock1','#5f6470','#e6edf5',''),
 ('GOLD_ORE','rock2','#6a6258','#ffc83a',''),('PLATINUM_ORE','rock3','#5c6268','#a8f0e8',''),('URANITE_ORE','rock1','#55604e','#9dff5a',''),('MERITIUM_ORE','rock2','#5a5270','#d08aff',''),
 ('IRON','ingot','#8a8f99','',''),('COPPER','ingot','#d9824a','',''),('ALUMINUM','ingot2','#c3ccd6','',''),('SILVER','ingot2','#dfe6ee','',''),
 ('GOLD','ingot','#f2b830','',''),('PLATINUM','ingot2','#9fe0d8','',''),('URANITE','rods','#6f8a5a','#9dff5a',''),('MERITIUM','hex','#8a5fd0','',''),
 ('PRECIOUS_STONES','gems','#e0508a','#4aa8ff','#5ad07a'),('QUARTZ_SAND','sand','#e6d6a8','#fff6d8',''),('SILICON_CRYSTALS','shards','#8fb8e8','',''),('DIAMONDS','diamond','#bfeaff','',''),
 ('AMMONIA_ICE','iceblock','#bfe8d0','',''),('ICE_WATER','icecube','#9fd4ff','#4aa8ff',''),('LIQUID_HYDROGEN','tank','#6fa8e8','#33415a','#dff0ff'),('LIQUID_NITROGEN','tank2','#8fd0c8','','#dffaf5'),
 ('HYDROCARBON','barrel','#5a4a3a','#e0a030',''),('FUEL','canister','#d04a3a','#33333e','#ffe08a'),('ANTIMATTER','sphere','#7a4ad0','',''),('EXOTIC_MATTER','swirl','#d04ac0','',''),
 ('FAB_MATS','beams','#c98a4b','',''),('PLASTICS','pellets','#e8e0d0','#5a8ad0','#e0508a'),('FERTILIZERS','sack','#b89a6a','#7a5a3a','#5ad07a'),('FABRICS','roll','#c86a8a','#f0d0dc',''),
 ('MACHINERY','gear','#9aa0a8','',''),('EQUIPMENT','toolbox','#d06a3a','#33333e',''),('SHIP_PLATING','plates','#8a96a8','',''),('SHIP_PARTS','wrench','#aab2bc','#ff9900',''),
 ('POLYNUCLEOTIDES','helix','#5ad0c0','#e0508a',''),('BIOCOMPOSITES','leafhex','#5ab86a','#8a7a5a',''),('EXPLOSIVES','bomb_b','#d04a3a','#33333e',''),('LAB_INSTRUMENTS','flask','#d8e4ee','#5ad07a',''),
 ('AMMUNITION','bullets','#c9a04a','#d86a3a',''),('FOOD','can','#c8c8d0','#d04a3a',''),('SUPERGRAINS','wheat','#e8c04a','#7aa84a',''),('CLOTHING','shirt','#5a8ad0','',''),
 ('JEWELRY','ring','#f2b830','#5ad0ff',''),('MEDICINE','medkit','#f0f0f0','#d83a3a',''),('DRUGS','pill','#f0f0f0','#d83a8a',''),('MOOD_REGULATORS','bottle','#e8a04a','#f0f0f0','#5a8ad0'),
 ('GENE_THERAPEUTICS','syringe','#bfe8d0','#2a8a5a',''),('VIRAL_AGENTS','virus','#8ad04a','#d04a3a',''),('FIREARMS','pistol','#6a6e78','#8a5a3a',''),('ASSAULT_RIFLES','rifle','#5a5e66','',''),
 ('LASER_RIFLES','laser','#6a7088','#ff5a5a',''),('MILITARY_EQUIPMENT','helmet','#6a7a4a','#33415a',''),('ELECTRONICS','pcb','#3a8a5a','#33333e','#f2b830'),('MICROPROCESSORS','chip','#44444e','#8a8f99',''),
 ('ADVANCED_CIRCUITRY','chip2','#2a5a8a','#f2b830',''),('NEURAL_CHIPS','chip3','#5a3a7a','#ff8ad0',''),('AI_MAINFRAMES','rack','#44444e','#2a2a32',''),('HOLOGRAPHICS','prism','#c8d8ee','#5ad0ff','#ff8ad0'),
 ('CYBER_IMPLANTS','eye','#a8b0ba','#33a0d0',''),('NANOBOTS','swarm','#a8d0e8','',''),('ROBOTIC_DRONES','drone','#8a96a8','#33a0d0',''),('QUANTUM_STABILIZERS','qring','#5a8ad0','',''),
 ('QUANTUM_DRIVES','qdrive','#7a6ad0','#33333e',''),('GRAVITON_EMITTERS','emitter','#8a5fd0','#33333e',''),('MICRO_FUSION_GENERATORS','core','#8a8f99','',''),('SHIP_SALVAGE','salvage','#8a7a6a','',''),
 ('RELIC_TECH','obelisk','#4a6a6a','#5affd0',''),('NOVEL_LIFEFORMS','blob','#6ad0a0','#1a1a22',''),('BOTANICAL_SPECIMENS','plantjar','#c8e0ee','#5ab86a','#7a5a3a'),('CULTURAL_ARTIFACTS','vase','#c8784a','#3a6a9a','')]
FIX={'k':'#05070c','h':'#ffffff','g':'#fff2b0'}
out={}; rects=[]; COLS=12; CELL=16
for i,(sym,shape,main,x,y) in enumerate(G):
    rows=S[shape].split('/'); assert len(rows)==12 and all(len(r)==12 for r in rows),(sym,shape,[len(r) for r in rows])
    pal=dict(FIX); pal.update(ramp(main)); 
    if x: pal['x']=x
    if y: pal['y']=y
    used=set(''.join(rows))-{'.'}; assert used<=set(pal),(sym,used-set(pal))
    out[sym]={'rows':rows,'palette':{k:pal[k] for k in sorted(used)}}
    ox,oy=(i%COLS)*CELL+2,(i//COLS)*CELL+2
    for r,row in enumerate(rows):
        for c,ch in enumerate(row):
            if ch!='.': rects.append(f'<rect x="{ox+c}" y="{oy+r}" width="1" height="1" fill="{pal[ch]}"/>')
assert len(out)==72,len(out)
ALT=[('FIREARMS','pistol_b','#6a6e78','#8a5a3a',''),('ASSAULT_RIFLES','rifle_b','#5a5e66','#8a5a3a',''),('LASER_RIFLES','laser_b','#6a7088','',''),('MILITARY_EQUIPMENT','helmet_b','#6a7a4a','#33415a',''),('AMMUNITION','bullets_b','#6a7a4a','#c9a04a',''),('EXPLOSIVES','bomb_b','#d04a3a','#33333e',''),('EXPLOSIVES_ONE','stick','#d04a3a','#33333e','')]
alts={}
for sym,shape,main,x,y in ALT:
    rows=S[shape].split('/'); pal=dict(FIX); pal.update(ramp(main))
    if x: pal['x']=x
    if y: pal['y']=y
    used=set(''.join(rows))-{'.'}; assert used<=set(pal),(sym,used-set(pal))
    alts[sym]={'rows':rows,'palette':{k:pal[k] for k in sorted(used)}}
W=COLS*CELL; H=((len(G)+COLS-1)//COLS)*CELL
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" shape-rendering="crispEdges"><rect width="{W}" height="{H}" fill="#0c0c10"/>{"".join(rects)}</svg>'
open(__import__('os').devnull,'w').write(svg)
json.dump({'about':"One 12x12 sprite per trade good that is not a ship part. '.' is empty; each sprite has its own palette.",'order':[g[0] for g in G],'goods':out},open('goods-art.json','w'),indent=0)
from PIL import Image
im=Image.new('RGB',(W,H),'#0c0c10'); px=im.load()
import re
for m in re.finditer(r'<rect x="(\d+)" y="(\d+)" width="1" height="1" fill="(#[0-9a-f]{6})"/>',svg):
    px[int(m[1]),int(m[2])]=tuple(int(m[3][i:i+2],16) for i in (1,3,5))
im.resize((W*6,H*6),Image.NEAREST).save('goods-preview.png'); print('ok',len(out),W,H)
