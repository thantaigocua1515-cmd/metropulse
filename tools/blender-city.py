"""Author and render the MetroPulse building catalog in Blender."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
import json
import math
import os
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_geometry import building, collection, material, M, panel, prism, rail, rgb, shrub, slab, tube, turning

spec = spec_from_file_location("sprite_projection", Path(__file__).with_name("render-blender-sprites.py"))
projection = module_from_spec(spec)
spec.loader.exec_module(projection)

PALETTE = {
    "cream": ("D2C4A8", "F1E7CA"), "red": ("8E3031", "D2544A"),
    "sky": ("356287", "5D94B5"), "sage": ("657F53", "A3BA76"),
    "solar": ("263761", "50659F"), "violet": ("694779", "B580BB"),
    "gold": ("BF8B4D", "EDBA67"), "water": ("338AA7", "60BCCE"),
    "cargo": ("2F6D63", "5BAC92"), "snow": ("CBDCDD", "EFF6FF"),
    "pink": ("D66791", "FBB8CB"), "foam": ("69C5B3", "B2F2DB"),
}
for key, (dark, light) in PALETTE.items():
    material(key,key.title(),dark,light,(.31,.64),24,.025,.14)


def plate(name,x,y,w,d,z,h,mat="stone", part="wall"):
    return slab(name,x,y,w,d,z,h,mat,part,.045)


def base(w=6.35,d=5.95,m="stone"):
    plate("Raised chamfered foundation",0,0,w,d,0,.16,m,"site")


def shell(x,y,w,d,z,h,m):
    return plate("Program envelope",x,y,w,d,z,h,m)


def sign(label,x,y,z,accent="lamp",width=.78):
    panel(label,(x,y,z),width,.32,"F","ink",accent,.043,.016)


def band(x,y,w,d,z,accent="mist"):
    plate("Floor band / coping",x,y,w,d,z,.11,accent,"detail")


def strip(x,y,w,d,z,h,number=3,frame="blue",front="glass",back="glass_dark"):
    for j in range(number):
        xx=x+(j-(number-1)/2)*(w-.30)/number
        for a,yy,gl in (("F",y-d/2-.022,front),("B",y+d/2+.022,back)):
            panel("Inset façade bay",(xx,yy,z),(w-.30)/number*.91,h,a,frame,gl,.061,.049)
    n=max(1,round(number*d/w))
    for j in range(n):
        yy=y+(j-(n-1)/2)*(d-.34)/n
        for a,xx in (("R",x+w/2+.02),("L",x-w/2-.02)):
            panel("Inset side bay",(xx,yy,z),(d-.34)/n*.88,h,a,frame,front,.055,.047)


def gable(name,x,y,w,d,z,rise,mat="tile",segments=7):
    d=d*.5
    profile=[(-d,0),(-d,.12),(0,rise+.15),(d,.12),(d,0),(0,rise)]
    prism(name,[(x-w/2,y+a,z+b) for a,b in profile],(w,0,0),mat,"roof",.045,True)
    for s in (-1,1):
        for r in range(1,segments):
            dy=d*r/segments
            zz=z+rise*(1-r/segments)+.14
            tube("Roof tile course",[(x-w*.51,y+s*dy,zz),(x+w*.51,y+s*dy,zz)],.031,mat,"roof",False)
    tube("Rounded roof ridge",[(x-w*.51,y,z+rise+.18),(x+w*.51,y,z+rise+.18)],.068,mat,"roof",False)


def condenser(x,y,z,mat="steel"):
    plate("Rooftop mechanical unit",x,y,.83,.67,z,.36,mat,"roof")
    for i in range(4):
        tube("Cooling grille",[(x-.29,y-.23+i*.14,z+.365),(x+.29,y-.23+i*.14,z+.365)],.024,"ink","roof",False)


def planting(x,y,z=.16,size=.34):
    for j in (-1,1):
        shrub("Planted shrubs",x+j*size*.56,y,z,size)


def canopy(x,y,w,z,m):
    plate("Projecting canopy",x,y,w,.82,z,.17,m,"detail")
    tube("Canopy edge trim",[(x-w/2+.1,y-.43,z+.10),(x+w/2-.1,y-.43,z+.10)],.028,"mist","detail",False)


def tank(name,x,y,z,w,h,m):
    turning(name,x,y,[(z,.44*w),(z+.08*h,.80*w),(z+.20*h,w),(z+.8*h,w),(z+.93*h,.82*w),(z+h,.38*w)],m)
    turning("Circumferential weld band",x,y,[(z+h*.32,w),(z+h*.34,w*1.04),(z+h*.41,w*1.04),(z+h*.43,w)],"steel")


def vent(x,y,z,h,mat="steel"):
    turning("Recessed exhaust stack",x,y,[(z,.31),(z+.09,.31),(z+.2,.25),(z+h-.17,.20),(z+h-.12,.27),
            (z+h,.27),(z+h,.16),(z+h-.25,.15),(z,.16)],mat,hollow=True)


def front_door(x,y,z,w=1.0,finish="wood",frame="ink"):
    panel("Recessed entrance",(x,y,z),w,1.11,"F",frame,finish,.098,.066,True)


def house(t,g):
    base(5.7,5.35,"grass")
    h=1.4+g*.85
    shell(0,.19,3.78,3.30,.16,h,"plaster")
    front_door(.50,-1.48,.75,.88)
    panel("Front casement",(-.84,-1.48,.91),1.12,.65,"F","blue","glass",sill=True)
    for side,x in (("R",1.93),("L",-1.93)):
        panel("Side casement",(x,.12,.96),1.22,.67,side,"blue","glass",sill=True)
    if t>=1:
        band(0,.19,3.93,3.49,h+.03)
        panel("Upper balcony doors",(0,-1.48,h-.13),1.85,.73,"F","blue","glass")
        plate("Cantilevered limestone balcony",0,-1.66,2.45,.91,h-.55,.15)
        rail("Balcony",-1.05,1.05,-2.04,h-.40)
    if t>=3:
        shell(1.76,.73,1.28,1.89,.16,.91,"cream")
        gable("Garden wing roof",1.76,.73,1.47,2.18,1.03,.39)
    gable("Terracotta main gable",0,.18,4.16,3.72,h+.13,.89+g*.22)
    planting(-2.13,-1.95)


def low_civic(t,g, facade, accent, emblem):
    base()
    h=1.53+g*.48
    shell(0,.23,4.87,3.79,.14,h,facade)
    strip(0,.23,4.87,3.79,.99,.78,3,accent)
    front_door(0,-1.77,.77,1.23,"glass_dark",accent)
    canopy(0,-1.85,2.75,1.31,accent)
    sign(emblem,0,-2.31,1.46,"lamp",1.13)
    band(0,.23,5.07,4.02,.16+h,accent)
    if t>=1:
        shell(.78,.39,2.57,2.17,h+.27,.48+g*.34,facade)
        band(.78,.39,2.73,2.32,h+.74+g*.34,accent)
        if t>=3:
            condenser(.97,.51,h+.86+g*.34)
    return h


def power(t,g):
    h=low_civic(t,g,"ink","blue","Power dispatch")
    for j in range(2+t//2):
        x=-2.18+j*.72
        vent(x,.90,h+.19,1.47+g*.67+j*.15,"slate")
        tube("Busbar bend",[(x,.9,h+.33),(x,.32,h+.43),(x,-.22,h+.37)],.059,"brass")
    for x in (-2.31,2.31):
        panel("Transformer grille",(x,-1.72,.64),.61,.56,"F","ink","steel",.06,.035)


def water(t,g):
    base()
    shell(-1.41,.10,2.1,2.73,.16,.98,"cream")
    front_door(-1.47,-1.31,.72)
    band(-1.41,.10,2.27,2.93,1.15,"blue")
    for x in (.35,1.81):
        for y in (-.72,.88):
            tube("Elevated tank bracing",[(x,y,.2),(1.10+(x-1.1)*.78,y*.75,1.86+g*.54)],.092,"steel",smooth=False)
    tank("Enamel water reservoir",1.09,.14,1.72+g*.52,1.16+g*.29,1.11+g*.46,"water")
    tube("Supply pipe along foundation",[(1.68,.45,2.43+g*.62),(2.20,.46,1.95+g*.32),(2.20,.46,.35),(-.53,.46,.32)],.074,"blue")
    if t>=2:
        tank("Secondary clarifier",-1.32,.57,1.16,.64,.76,"mist")


def mart(t,g):
    h=low_civic(t,g,"cream","red","Shop fascia")
    for j in range(9):
        x=(j-4)*.33
        prism("Canvas awning stripes",[(x-.16,-1.70,1.78),(x-.16,-2.58,1.53),
              (x-.16,-2.58,1.36),(x-.16,-1.70,1.69)],(.32,0,0),"red" if j%2 else "cream","detail")
    for x in (-1.64,1.64):
        plate("Produce display",x,-2.06,.63,.44,.18,.32,"wood","detail")
    if t>=3:
        condenser(.68,-.11,h+.86+g*.34)


def tech(t,g):
    base(6.32,5.92)
    h=2.45+3.06*g
    band(0,0,4.51,4.41,.21,"mist")
    turning("Tapered technology spire",0,.06,[(.22,1.42),(.42,1.48),(h*.62,.98),
            (h*.91,.57),(h,.22),(h+.12,.15)],"glass",lobes=.18)
    for j in range(4):
        a=math.pi*(.25+j*.5)
        x,y=math.cos(a),math.sin(a)
        tube("Spire structural spar",[(1.57*x,1.57*y,.27),(1.27*x,1.27*y,h*.42),
             (.92*x,.92*y,h*.76),(.46*x,.46*y,h+.04)],.079,"mist")
    for j in range(t+1):
        z=h*(.29+j*.083)
        tank("Spire equipment collar",0,.06,z,1.44-.115*j,.11,"water")
    tube("Communications aerial",[(0,.06,h),(0,.06,h+.54)],.046,"brass",smooth=False)


def tower(t,g,kind):
    base(6.23,5.86)
    cols={"apartment":("cream","brick"),"office":("blue","mist")}
    wall,trim=cols[kind]
    shell(0,.18,4.81,4.08,.16,1.08,wall)
    strip(0,.18,4.81,4.08,.68,.66,3,trim)
    canopy(.08,-2.02,2.69,1.03,trim)
    band(0,.18,5.06,4.28,1.24,trim)
    floors=1+t
    z=1.36
    for i in range(floors):
        width=3.65+g*.39
        depth=3.39+g*.26
        h=.49+g*.11
        shell(0,.22,width,depth,z,h,wall)
        band(0,.22,width+.13,depth+.15,z+h,trim)
        strip(0,.22,width,depth,z+h*.51,h*.74,3,trim)
        if kind=="apartment" and i%2==0:
            plate("Residential projecting balcony",-.61,-1.5,2.02,.63,z+.04,.085,"stone","detail")
        z+=h+.106
    condenser(0,.35,z,trim)
    if kind=="office":
        for yy in (-1.16,1.38):
            tube("Champagne façade fin",[(1.81,yy,1.36),(1.81,yy,z)],.051,"brass",smooth=False)
    planting(-2.18,-2.21)


def fire(t,g):
    h=low_civic(t,g,"brick","red","Fire station siren")
    for x in (-1.50,.03,1.58):
        panel("Fire appliance rollup",(x,-1.85,.85),1.37,1.10,"F","red","steel",.10,.055)
        for y in range(4):
            tube("Garage rollup groove",[(x-.51,-1.93,.55+y*.19),(x+.51,-1.93,.55+y*.19)],.014,"ink",smooth=False)
    shell(-1.66,.84,1.14,1.07,h+.27,1.09+g*.48,"red")
    vent(-1.67,.85,h+1.39+g*.48,.44,"mist")


def police(t,g):
    h=low_civic(t,g,"sky","blue","Police station sign")
    canopy(.07,-2.00,3.1,1.66,"blue")
    for xx in (-2.17,2.17):
        tube("Gate beacon",[(xx,-2.11,.14),(xx,-2.11,.91)],.06,"steel")
        tank("Blue perimeter lamp",xx,-2.11,.91,.13,.21,"water")
    tube("Radio aerial",[(1,.66,h+1.15),(1,.66,h+1.92+g*.25)],.042,"steel",smooth=False)


def school(t,g,uni=False):
    base(6.50,6.0,"grass")
    h=1.34+g*.62
    for xx in (-1.63,1.63):
        shell(xx,.22,2.32,3.27,.16,h,"brick" if uni else "cream")
        strip(xx,.22,2.32,3.27,.98,.65,2,"blue")
        gable("Classroom wing roof",xx,.22,2.63,3.62,h+.15,.59,"brick" if uni else "tile",5)
    shell(0,.43,1.71,2.02,.16,h+.64,"cream")
    front_door(0,-.65,.77,1.17,"wood")
    gable("Central bell pavilion",0,.43,2.06,2.36,h+.75,.64,"tile",6)
    if t>=2:
        turning("Clock / bell cupola",0,.43,[(h+1.28,.33),(h+1.38,.35),(h+1.76+g*.23,.31),
                (h+1.92+g*.23,.16)],"brass")
    for x in (-1.94,1.94):
        planting(x,-2.02)


def market(t,g):
    base(6.64,6.2)
    tents=2+min(t,3)
    for j in range(tents):
        x=(j-(tents-1)/2)*5.22/tents
        w=4.9/tents
        plate("Market stall counter",x,-.71,w,.58,.18,.59,"wood","detail")
        for a in (-.43,.43):
            tube("Fabric canopy upright",[(x+w*a,-.96,.16),(x+w*a,-.96,1.55+g*.45)],.035,"steel",smooth=False)
        gable("Food-stall fabric",x,.01,w+.17,2.05,1.51+g*.45,.38,("red","gold","violet")[j%3],3)
    tube("Night market string of lanterns",[(-2.49,-1.9,2.07+g*.33),(0,-1.9,1.82+g*.33),(2.49,-1.9,2.07+g*.33)],.018,"ink")
    for j in range(7):
        x=(j-3)*.74
        tank("Glowing market lantern",x,-1.9,1.59+g*.33+.024*abs(j-3)**2,.14,.25,"lamp")
    for j in range(t):
        x,y=(-2.05+(j%3)*1.42,1.77) if j<3 else (2.17,1.13-(j-3)*2.43)
        plate("Open market counter",x,y,1.03,.81,.16,.50,"wood","detail")
        gable("Open market parasol",x,y,1.18,1.06,1.13+g*.22,.34,("sky","cargo","violet")[j%3],3)


def park(t,g):
    base(6.46,6.15,"grass")
    tank("Central stepped fountain pedestal",0,0,.17,1.00+g*.24,.22,"stone")
    tank("Shallow turquoise pool",0,0,.32,.83+g*.21,.09,"water")
    turning("Sculpted fountain jet",0,0,[(.38,.1),(.62,.14),(.85+g*.18,.08),(1.02+g*.23,.04)],"foam")
    for j in range(4+t//2):
        a=j*math.tau/(4+t//2)
        x,y=2.16*math.cos(a),2.02*math.sin(a)
        turning("Canopy tree",x,y,[(.20,.10),(.65,.16),(.72,.40),(1.13,.55),(1.61+g*.42,.49),(1.88+g*.42,.12)],"leaf","site",lobes=.12)
    for xx in (-1.27,1.27):
        plate("Park radial paving",xx,-1.99,.61,1.26,.163,.04,"stone","site")
        plate("Park teak bench",xx,-1.52,.88,.25,.32,.12,"wood","detail")


def build_hq(t,g):
    h=low_civic(t,g,"stone","gold","Construction office")
    x,y=-2.21,.57
    z=h+1.63+g*.65
    tube("Tower crane boom and mast",[(x,y,.16),(x,y,z),(2.47,y,z)],.071,"yellow",smooth=False)
    tube("Load suspension line",[(2.16,y,z),(2.16,y,z-.91)],.022,"ink",smooth=False)
    for zz in (.52,1.14,1.76,2.38):
        tube("Crane diagonal truss",[(x-.14,y,zz),(x+.13,y,zz+.38),(x-.14,y,zz+.62)],.041,"yellow",smooth=False)
    plate("Suspended crane ballast",2.16,y,z-1.02,.55,.42,.26,"slate","detail")


def hospital(t,g):
    entrance=low_civic(t,g,"mist","water","Emergency entrance")
    for j in range(t):
        z=entrance+.14+j*.46
        shell(-.35,.52,3.14,2.81,z,.44,"mist")
        strip(-.35,.52,3.14,2.81,z+.22,.29,3,"water")
    h=entrance+t*.46
    x=-1.56
    tube("Red cross • vertical",[(x,-2.12,1.75),(x,-2.12,1.12)],.085,"red",smooth=False)
    tube("Red cross • horizontal",[(x-.28,-2.12,1.43),(x+.28,-2.12,1.43)],.085,"red",smooth=False)
    plate("Medical rooftop landing pad",-1.04,.78,1.55,1.53,h+.32,.12,"slate","roof")
    for xx in (-1.39,-.73):
        tube("Landing pad H",[(xx,.33,h+.46),(xx,1.26,h+.46)],.040,"mist",smooth=False)
    tube("Landing pad crossbar",[(-1.39,.8,h+.46),(-.73,.8,h+.46)],.040,"mist",smooth=False)


def waste(t,g):
    base(6.65,6)
    h=1.57+g*.55
    shell(-.61,.18,4.42,3.98,.16,h,"brick")
    strip(-.61,.18,4.42,3.98,1,.68,3,"ink")
    for i in range(3):
        x=-2.94+1.57*i
        prism("Sawtooth folded industrial roof",[(x,-1.96,h+.14),(x+1.19,-1.96,h+.97),
            (x+1.38,-1.96,h+1.04),(x+1.49,-1.96,h+.18),(x+1.59,-1.96,h+.14)],(0,4.24,0),"blue","roof",.027,True)
        for j in range(6):
            y=-1.84+j*.69
            tube("Industrial standing seam",[(x+.06,y,h+.20),(x+1.31,y,h+1.02)],.023,"steel","roof",False)
    for j in range(2):
        y=-1+j*1.84
        tank("Waste plant process vessel",2.21,y,.18,.54,1.28+g*.43,"mist")
        tube("Copper return pipe",[(2.2,y,1.46+g*.43),(2.18,y,1.88+g*.51),(1.8,y,2.01+g*.56),(1.52,y,1.8+g*.52)],.065,"brass")
        vent(-2.21+j*.79,.77,h+.71,1.03+g*.33+j*.18)
    panel("Waste collection shutter",(-1.28,-1.9,.79),1.73,1.06,"F","ink","steel")


def solar(t,g):
    base(6.61,6.19,"grass")
    cols=2+min(2,t//2)
    for j in range(3):
        y=-1.83+j*1.65
        for i in range(cols):
            x=(i-(cols-1)/2)*5.13/cols
            w=4.91/cols
            z=.49+g*.29
            tube("PV pylon",[(x,y,.17),(x,y,z+.08)],.064,"steel","roof",False)
            prism("Tilted solar module",[(x-w/2,y-.63,z),(x+w/2,y-.63,z),(x+w/2,y+.60,z+.49),(x-w/2,y+.60,z+.49)],
                  (0,0,.081),"solar","roof",.033)
            for k in (-1,0,1):
                xx=x+k*w*.27
                tube("Photovoltaic cell busbar",[(xx,y-.59,z+.09),(xx,y+.56,z+.55)],.017,"steel","roof",False)
    condenser(2.28,2.18,.17)


def mall(t,g):
    h=low_civic(t,g,"violet","mist","Galleria front sign")
    tank("Rounded corner rotunda",1.54,-.35,.16,1.25,1.98+g*.61,"glass")
    band(1.5,-.25,2.63,2.49,2.03+g*.61,"violet")
    for x in (-1.78,-1.14,-.50,.12,.76):
        tube("Rotunda canopy grille",[(x,-2.31,1.51),(x,-1.72,1.85)],.045,"brass",smooth=False)


def bank(t,g):
    h=low_civic(t,g,"cream","stone","Bank seal")
    for j in range(4):
        x=(j-1.5)*.84
        turning("Fluted portico stone column",x,-2.0,[(.18,.23),(.29,.23),(.38,.16),
            (1.43+g*.20,.15),(1.55+g*.20,.23),(1.67+g*.20,.23)],"cream",lobes=.13)
    gable("Bank pediment",0,-1.91,3.83,1.42,1.65+g*.22,.54,"gold",4)


def cyber(t,g):
    h=low_civic(t,g,"ink","cargo","Security portal")
    for j in range(3+t//2):
        vent(-1.85+j*.73,.98,h+.38,.40+g*.19,"blue")
    for xx in (-1.35,1.35):
        tube("Teal data-light trace",[(xx,-1.78,.35),(xx,-1.83,1.45),(xx*.67,-1.84,1.82+g*.30)],.044,"foam",smooth=False)
    tank("Dish pedestal",-.71,.30,h+.20,.41,.71+g*.51,"water")


def metro(t,g):
    base(6.62,6.15)
    for x in (-1.75,1.75):
        shell(x,.34,1.14,4.02,.16,1.23+g*.38,"cream")
    for y in (-1.59,-.90,-.21,.48,1.17,1.86):
        tube("Vaulted metro truss",[(-2.29,y,.24),(-2.24,y,1.26+g*.37),(-1.41,y,2.24+g*.37),
             (0,y,2.58+g*.45),(1.41,y,2.24+g*.37),(2.24,y,1.26+g*.37),(2.29,y,.24)],.072,"steel")
    for xx,zz in ((-1.66,1.99),(0,2.56),(1.66,1.99)):
        tube("Vault longitudinal rail",[(xx,-1.73,zz+g*.43),(xx,2.02,zz+g*.43)],.092,"glass",smooth=False)
    for k in range(7):
        plate("Passenger stair tread",0,-2.40+k*.28,2.24,.29,.16,.14+k*.067,"slate","detail")
    sign("Metro station entrance",0,-1.68,1.79+g*.32,"water",.97)


def port(t,g):
    base(6.64,6.18,"water")
    plate("Quay concrete",-.23,.61,5.98,4.71,.16,.18,"stone")
    for j in range(4+t//2):
        x=(j%3-1)*1.40
        y=.11+(j//3)*.91
        plate("Stamped shipping container",x,y,1.26,.78,.34,.57,("red","sky","cargo")[j%3],"detail")
        for k in (-.34,0,.34):
            tube("Container upright rib",[(x+k,y-.405,.4),(x+k,y-.405,.85)],.025,"steel",smooth=False)
    h=2.11+g*.63
    tube("Cargo crane",[(2.49,1.79,.35),(2.49,1.79,h),(2.49,-1.23,h),(1.38,-1.45,h)],.087,"yellow",smooth=False)
    tube("Cargo crane hoist",[(1.38,-1.45,h),(1.38,-1.45,.86)],.025,"ink",smooth=False)
    prism("Berthed coastal cargo vessel",footprint_boat(),(0,0,.38),"blue","site",.049,True)
    plate("Coaster deck cabin",-1.58,-1.93,.71,.52,.54,.33,"mist","detail")


def footprint_boat():
    return [(-2.58,-2.33,.15),(-.40,-2.32,.15),(.07,-2.0,.15),(-.44,-1.63,.15),(-2.54,-1.63,.15)]


def wind(t,g):
    base(6.47,6.09,"grass")
    for x,y,s in ((-.94,.59,1),(.96,-.81,.78),(1.55,1.35,.65)):
        if s<.7 and t<2:
            continue
        z=2.68+g*.73
        turning("Tapered wind turbine shaft",x,y,[(.16,.24*s),(.32,.24*s),(.45,.17*s),(z*s,.105*s)],"mist")
        tank("Turquoise turbine footing",x,y,.18,.32*s,.24,"blue")
        tube("Turbine nacelle",[(x,y+.17,z*s),(x,y-.19,z*s)],.16*s,"steel",smooth=False)
        for i in range(3):
            a=i*math.tau/3+.14
            def p(r,offset):
                return (x+s*(math.sin(a)*r+math.cos(a)*offset),y-.26*s,z*s+s*(math.cos(a)*r-math.sin(a)*offset))
            prism("Airfoil rotor blade",[p(.02,-.13),p(.39,-.19),p(1.36,-.060),p(1.49,.04),p(.56,.17),p(.19,.12)],
                  (0,.048*s,0),"mist","roof",.024)


def wonder(t,g):
    base(6.66,6.18,"stone")
    for j in range(3+t//2):
        r=2.65-j*.41
        tank("Stepped circular plaza",0,0,.16+j*.22,r,.22,"mist" if j%2==0 else "violet")
    for i in range(3):
        a=i*math.tau/3
        tube("Twisted sculptural arch",[(math.cos(a+k*.35)*r,math.sin(a+k*.35)*r,.41+k*(.48+g*.15))
              for k,r in enumerate((1.38,1.65,1.32,.60,.10))],.12,"brass")
    turning("Faceted crystal beacon",0,0,[(1.16,.26),(1.56,.78),(2.4+g*.38,.57),(3.21+g*1.0,.02)],"water")


def stadium(t,g):
    base(6.72,6.25)
    plate("Stadium grass pitch",0,0,3.6,2.71,.16,.11,"grass","site")
    for i in range(3+t//2):
        z=.24+i*.17
        w=3.63+i*.405
        d=2.83+i*.40
        tube("Stepped spectator bowl ring",[(-w/2,-d/2+.24,z),(-w/2+.24,-d/2,z),(w/2-.24,-d/2,z),
             (w/2,-d/2+.24,z),(w/2,d/2-.24,z),(w/2-.24,d/2,z),(-w/2+.24,d/2,z),(-w/2,d/2-.24,z),
             (-w/2,-d/2+.24,z)],.137,("blue","steel","mist")[i%3],smooth=False)
    tube("Pitch centre stripe",[(0,-1.21,.285),(0,1.21,.285)],.023,"mist",smooth=False)
    for xx in (-2.43,2.43):
        for yy in (-1.75,1.75):
            tube("Stadium floodlight",[(xx,yy,.16),(xx,yy,1.42+g*.49),(xx*.88,yy,1.64+g*.49)],.057,"steel")
            plate("Stadium lamp head",xx*.89,yy,.40,.31,1.57+g*.49,.205,"lamp","roof")


def museum(t,g):
    h=low_civic(t,g,"cream","gold","City history museum")
    for xx in (-1.42,-.48,.48,1.42):
        tube("Museum entry column",[(xx,-1.95,.16),(xx,-1.95,1.33),(xx,-1.95,1.46)],.102,"stone",smooth=False)
    gable("Museum long exhibition roof",0,.31,5.02,3.88,h+.23,.62+g*.21,"tile")
    tank("Central bronze exhibition dome",.48,.60,h+.55,.66+g*.18,.88+g*.3,"brass")


def airport(t,g):
    base(6.66,6.15,"slate")
    shell(-1.11,.41,3.10,3.72,.16,1.19+g*.59,"mist")
    strip(-1.11,.41,3.10,3.72,.93,.69,3,"blue")
    gable("Terminal lightweight canopy",-1.12,.41,3.43,4.14,1.30+g*.58,.53,"steel")
    turning("Airport control tower",1.73,1.43,[(.16,.34),(.31,.34),(1.38+g*.58,.21),(1.66+g*.58,.36),
            (1.76+g*.58,.54),(2.08+g*.64,.54),(2.18+g*.64,.37)],"glass")
    prism("Apron aircraft swept planform",[(x+1.58,y-1.14,.33) for x,y in (
          (0,-1.15),(.16,-.87),(.18,-.32),(1.14,.30),(1.15,.54),(.20,.27),(.17,.80),(.50,.98),
          (.47,1.11),(0,1.03),(-.47,1.11),(-.50,.98),(-.17,.80),(-.20,.27),(-1.15,.54),(-1.14,.30),(-.18,-.32),(-.16,-.87))],
          (0,0,.127),"mist","site",.054,True)
    for i in range(4):
        plate("Apron guidance marking",2.94,-1.99+i*.56,.10,.33,.163,.027,"yellow","site")


FAMILIES = dict(
    house_small=house,power_plant=power,water_tower=water,mini_mart=mart,
    apartment=lambda t,g:tower(t,g,"apartment"),fire_station=fire,police_station=police,
    school=school,night_market=market,park=park,construction_hq=build_hq,hospital=hospital,waste_plant=waste,
    office_tower=lambda t,g:tower(t,g,"office"),solar_plant=solar,mall=mall,bank=bank,cyber_hub=cyber,
    metro_station=metro,tech_tower=tech,university=lambda t,g:school(t,g,True),
    trade_port=port,wind_farm=wind,metro_wonder=wonder,stadium=stadium,museum=museum,airport=airport,
)


SKINS = {
    "tet": ("D26C45","B02E2F","E8B64D","2B7270"),
    "noel": ("B3C9CF","31645A","D4EEF4","52789D"),
    "cyberpunk": ("43516E","482C62","EE548D","35C8CC"),
    "sakura": ("E5CCBE","B76378","8A5A63","65A9B5"),
    "desert": ("D0A47C","A86A4D","E6B772","388989"),
    "jungle": ("A8A681","486F52","89A55C","4F9890"),
    "ocean": ("C4E3D6","478D9F","DE8D83","37B3C3"),
    "steampunk": ("A79282","775741","CD9A5F","5A9294"),
}


def recolor_key(key, color, mix):
    ramp=next(n for n in M[key].node_tree.nodes if n.type=="VALTORGB").color_ramp
    light=rgb(color)
    for i, element in enumerate(ramp.elements):
        shade=.63 if i==0 else 1
        element.color=tuple(a*(1-mix)+b*mix*shade for a,b in zip(element.color[:3],light[:3]))+(1,)
    M[key].diffuse_color=ramp.elements[-1].color


def palette(skin):
    if skin=="default":
        return
    stone, roof, metal, glass=SKINS[skin]
    for keys,color,mix in ((("stone",),stone,.27),
                           (("cream","plaster","mist"),stone,.72),
                           (("tile",),roof,.91),
                           (("brick","blue","sky","violet"),roof,.47),
                           (("brass","gold","steel"),metal,.67),
                           (("glass","water"),glass,.76)):
        for key in keys:
            recolor_key(key,color,mix)
    if skin=="cyberpunk":
        for key,color in (("foam",glass),("pink",metal)):
            recolor_key(key,color,.85)
            nodes=M[key].node_tree.nodes
            shader=nodes["Principled BSDF"]
            ramp=next(n for n in nodes if n.type=="VALTORGB")
            M[key].node_tree.links.new(ramp.outputs[0],shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value=.65


def ornaments(skin,t):
    x,y=2.35,-1.95
    if skin=="tet":
        tube("Tết • lantern gate",[(x-.54,y,.15),(x-.54,y,1.39),(x+.26,y,1.39),(x+.26,y,.15)],.048,"red",smooth=False)
        for j in range(2):
            xx=x-.42+j*.57
            tube("Tết • hanging silk cord",[(xx,y,1.39),(xx,y,1.26)],.02,"gold",smooth=False)
            tank("Tết • vermilion lantern",xx,y,.95,.13,.30,"red")
        shrub("Tết • yellow apricot blossom",x-.48,y+.42,.17,.39,"gold")
        for xx in (x-.54,x+.26):
            plate("Tết • gold couplet ribbon",xx,y-.11,.13,.045,.52,.57,"gold","detail")
    elif skin=="noel":
        for j in range(3):
            plate("Noel • drifted snow",x-.54+j*.35,y+.13,.38,.39,.15+j*.01,.10,"snow","site")
        for j in range(3):
            z=.26+j*.32
            k=1-j*.23
            turning("Noel • layered evergreen",x,y,[(z,.43*k),(z+.09,.47*k),(z+.44,.06*k)],"leaf")
            turning("Noel • snow on evergreen",x,y,[(z+.13,.44*k),(z+.19,.36*k),(z+.46,.055*k)],"snow")
        tank("Noel • bauble",x,y,1.35,.10,.18,"gold")
    elif skin=="cyberpunk":
        tube("Cyberpunk • illuminated bollard",[(x,y,.16),(x,y,1.23)],.075,"ink",smooth=False)
        panel("Cyberpunk • neon kiosk",(x,y-.05,1.00),.65,.50,"F","ink","foam",.049,.045)
        for j in range(3):
            tube("Cyberpunk • neon traces",[(x-.53,y+.29,.21),(x-.53,y-.36,.21),(x-.15+j*.26,y-.36,.21)],.022,"pink",smooth=False)
    elif skin=="sakura":
        for xx in (x-.58,x+.16):
            tube("Sakura • torii post",[(xx,y,.16),(xx,y,1.19)],.065,"red",smooth=False)
        tube("Sakura • torii lintel",[(x-.74,y,1.22),(x-.21,y,1.13),(x+.32,y,1.25)],.08,"red")
        tube("Sakura • plum trunk",[(x,y+.61,.16),(x-.18,y+.61,.69),(x-.41,y+.59,1.15)],.065,"wood")
        for xx,yy in ((x-.32,y+.6),(x-.08,y+.46),(x-.54,y+.67)):
            shrub("Sakura • pink blossom",xx,yy,.93,.33,"pink")
    elif skin=="desert":
        plate("Desert • sandstone planter",x,y,.64,.56,.16,.25,"gold","site")
        tube("Desert • succulent branch",[(x,y,.35),(x,y,1.25)],.085,"sage")
        tube("Desert • forked succulent branch",[(x,y,.62),(x-.23,y,.76),(x-.23,y,1.01)],.065,"sage")
        for j in range(3):
            plate("Desert • short awning louvre",x-.22+j*.22,y+.43,.19,.60,.90,.095,"gold","detail")
    elif skin=="jungle":
        for j in range(4):
            shrub("Jungle • moss clump",x-.71+j*.27,y,.23,.27)
        for j in range(3):
            xx=x-.56+j*.26
            tube("Jungle • climbing vine",[(xx,y,.20),(xx-.04,y,.53),(xx+.15,y,.71),(xx+.09,y,1.19)],.043,"leaf")
            shrub("Jungle • trailing leaves",xx+.11,y,1.09,.31)
    elif skin=="ocean":
        for j in range(3):
            xx=x-.15+j*.24
            tube("Ocean • forked coral",[(xx,y,.17),(xx-.08,y,.48),(xx+.06,y,.79+j*.09)],.055,"pink")
            tube("Ocean • branching coral",[(xx,y,.37),(xx+.12,y,.52),(xx+.20,y,.71)],.032,"foam")
        turning("Ocean • scalloped shell",x-.61,y,[(.16,.12),(.28,.24),(.48,.31),(.65,.08)],"cream",lobes=.31)
    elif skin=="steampunk":
        for j in range(2):
            xx=x-.44+j*.48
            tank("Steampunk • riveted brass vessel",xx,y,.17,.20,.59+j*.28,"brass")
        tube("Steampunk • stepped manifold",[(x-.44,y,.71),(x-.48,y,1.13),(x-.21,y,1.26),(x+.04,y,1.16),(x+.04,y,.94)],.075,"brass")
        for i in range(8):
            a=math.tau*i/8
            xx=x-.62+.27*math.cos(a)
            zz=.51+.27*math.sin(a)
            tube("Steampunk • gear spoke",[(x-.62,y-.19,.51),(xx,y-.19,zz)],.037,"steel",smooth=False)
    if skin!="default" and t>=3:
        plate("Skin • coloured tile inlay",-.64,-2.22,.66,.64,.16,.05,("gold" if skin in ("tet","desert","steampunk") else "foam"),"site")


def light_rig(scene):
    sun=bpy.data.objects.new("Soft key",bpy.data.lights.new("Soft key","SUN"))
    scene.collection.objects.link(sun)
    sun.rotation_euler=Vector((-4,7,-12)).to_track_quat("-Z","Y").to_euler()
    sun.data.energy,sun.data.angle,sun.data.color=2.7,.20,(1,.89,.79)
    area=bpy.data.objects.new("Warm rim",bpy.data.lights.new("Warm rim","AREA"))
    scene.collection.objects.link(area)
    area.location=(-.9,1.7,2.7)
    area.rotation_euler=(-area.location).to_track_quat("-Z","Y").to_euler()
    area.data.energy,area.data.shape,area.data.size,area.data.color=32,"DISK",3,(1,.91,.81)
    scene.world=bpy.data.worlds.new("Sky fill")
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value=(.67,.77,.90,1)
    bg.inputs[1].default_value=.46
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=.43


def purge(root):
    for ob in list(root.all_objects):
        data=ob.data
        bpy.data.objects.remove(ob,do_unlink=True)
        if isinstance(data,bpy.types.Mesh):
            bpy.data.meshes.remove(data)
        elif isinstance(data,bpy.types.Curve):
            bpy.data.curves.remove(data)
    for child in list(root.children):
        bpy.data.collections.remove(child)
    bpy.data.collections.remove(root)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--skin",choices=("default",*SKINS),required=True)
    cli.add_argument("--families",nargs="+",choices=tuple(FAMILIES),default=tuple(FAMILIES))
    cli.add_argument("--levels",nargs="+",type=int,choices=range(1,26),default=range(1,26))
    cli.add_argument("--rotations",nargs="+",type=int,choices=range(4),default=range(4))
    cli.add_argument("--threads",type=int,default=8)
    cli.add_argument("--samples",type=int,default=4)
    cli.add_argument("--no-denoise",action="store_true")
    cli.add_argument("--engine",choices=("CYCLES","BLENDER_EEVEE_NEXT"),default="CYCLES")
    cli.add_argument("--blend",type=Path,help="Save a single modeled family/level without rendering")
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.blend and len(args.families)*len(args.levels)!=1:
        cli.error("--blend requires exactly one family and level")
    args.out.mkdir(parents=True,exist_ok=True)
    metrics={"size":[projection.WIDTH,projection.HEIGHT],"anchor":list(projection.ANCHOR),"tile":[192,96]}
    projection_file=args.out/"projection.json"
    working=projection_file.with_suffix(f".{os.getpid()}.json")
    working.write_text(json.dumps(metrics)+"\n")
    try:
        os.link(working,projection_file)
    except FileExistsError:
        if json.loads(projection_file.read_text())!=metrics:
            raise ValueError("Sprite set has a different projection")
    finally:
        working.unlink()
    scene=bpy.context.scene
    light_rig(scene)
    palette(args.skin)
    projection.configure(scene,args)
    if args.no_denoise:
        scene.cycles.use_denoising=False
    turntable=bpy.data.objects.new("Sprite turntable",None)
    scene.collection.objects.link(turntable)
    turntable.instance_type="COLLECTION"
    start=time.monotonic()
    for gid in args.families:
        folder=args.out/args.skin/gid
        folder.mkdir(parents=True,exist_ok=True)
        for level in args.levels:
            jobs=[(rot,folder/f"{level:02d}_{rot}.png") for rot in args.rotations]
            jobs=[(r,p) for r,p in jobs if not p.exists()]
            if not jobs and not args.blend:
                continue
            root=building(f"{args.skin}/{gid}/{level:02d}",0)
            growth=(level-1)/24
            tier=sum(level>=threshold for threshold in (4,7,11,16,21))
            FAMILIES[gid](tier,growth)
            ornaments(args.skin,tier)
            bpy.context.view_layer.update()
            turntable.instance_collection=root
            turntable.scale=(.116*(.90+.10*growth),.116*(.90+.10*growth),.116*(.90+.10*growth))
            scene.collection.children.unlink(root)
            if args.blend:
                bpy.context.preferences.filepaths.save_version=0
                bpy.ops.wm.save_as_mainfile(filepath=str(args.blend))
                return
            for rot,path in jobs:
                turntable.rotation_euler.z=projection.FACING[rot]
                tmp=path.with_suffix(".render.png")
                frame_start=time.monotonic()
                scene.render.filepath=str(tmp)
                bpy.ops.render.render(write_still=True)
                os.replace(tmp,path)
                print(f"FRAME {args.skin}/{gid}/{path.name} {time.monotonic()-frame_start:.3f}s",flush=True)
            turntable.instance_collection=None
            bpy.context.view_layer.update()
            purge(root)
    print(f"BATCH {args.skin} {time.monotonic()-start:.1f}s",flush=True)


if __name__=="__main__":
    main()
