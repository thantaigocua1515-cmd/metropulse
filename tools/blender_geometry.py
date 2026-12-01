import math

import bmesh
import bpy
from mathutils import Vector


scene = bpy.context.scene
M = {}
groups = {}
origin = Vector((0, 0, 0))


def collection(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def building(title, x):
    global origin, groups
    origin = Vector((x, 0, 0))
    root = collection(title, scene.collection)
    groups = {key: collection(label, root) for key, label in (
        ("site", "01  |  Site & landscaping"), ("wall", "02  |  Massing & envelope"),
        ("detail", "03  |  Façade & fixtures"), ("roof", "04  |  Roof & plant"))}
    return root


def rgb(code):
    v = tuple(int(code[i:i+2], 16) / 255 for i in (0, 2, 4))
    return tuple(c / 12.92 if c < .04045 else ((c + .055) / 1.055) ** 2.4 for c in v) + (1,)


def material(key, label, dark, light, rough, grain, bump, metal=0, glow=0):
    mat = M[key] = bpy.data.materials.new(label)
    mat.diffuse_color = rgb(light)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    bs = n.get("Principled BSDF")
    bs.location = (460, 60)
    n.get("Material Output").location = (770, 60)
    bs.inputs["Metallic"].default_value = metal
    tex = n.new("ShaderNodeTexCoord")
    tex.location = (-850, 110)
    noise = n.new("ShaderNodeTexNoise")
    noise.location = (-610, 110)
    noise.inputs["Scale"].default_value = grain
    noise.inputs["Detail"].default_value = 3
    source = tex.outputs["Object"]
    if key == "wood":
        stretch = n.new("ShaderNodeVectorMath")
        stretch.operation = "MULTIPLY"
        stretch.inputs[1].default_value = (2, 2, .17)
        stretch.location = (-835, -100)
        l.new(source, stretch.inputs[0])
        source = stretch.outputs[0]
    l.new(source, noise.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.location = (-300, 220)
    for element, pos, color in zip(ramp.color_ramp.elements, (.17, .85), (dark, light)):
        element.position, element.color = pos, rgb(color)
    l.new(noise.outputs["Fac"], ramp.inputs[0])
    l.new(ramp.outputs[0], bs.inputs["Base Color"])
    roughness = n.new("ShaderNodeMapRange")
    roughness.location = (-280, -30)
    roughness.inputs["To Min"].default_value, roughness.inputs["To Max"].default_value = rough
    l.new(noise.outputs["Fac"], roughness.inputs["Value"])
    l.new(roughness.outputs[0], bs.inputs["Roughness"])
    relief = n.new("ShaderNodeBump")
    relief.location = (180, -180)
    relief.inputs["Strength"].default_value = .22
    relief.inputs["Distance"].default_value = bump
    l.new(noise.outputs["Fac"], relief.inputs["Height"])
    l.new(relief.outputs[0], bs.inputs["Normal"])
    if glow:
        l.new(ramp.outputs[0], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = glow


for args in (
    ("stone","Limestone • sanded","A8A394","E8DCC0",(.48,.72),14,.045),
    ("plaster","Lime plaster • shell","D3B48E","F8ECD5",(.47,.68),18,.028),
    ("slate","Basalt • honed","34484E","6F8283",(.42,.63),18,.035),
    ("grass","Moss • plot lawn","647E47","A9BA71",(.70,.92),11,.07),
    ("leaf","Foliage • olive","2F5C43","81AD59",(.48,.75),12,.07),
    ("buds","Bougainvillea • magenta","A63460","EF92AA",(.47,.65),15,.04),
    ("tile","Terracotta • fired tile","973F2A","E58354",(.40,.68),22,.037),
    ("tile2","Terracotta • copper red","AD5137","DE714C",(.44,.71),24,.045),
    ("wood","Teak • oiled grain","5E3523","B7784F",(.32,.62),17,.055),
    ("blue","Enamel • petrol teal","143C4C","306D76",(.24,.43),20,.018,.36),
    ("ink","Steel • graphite","182C36","394F56",(.28,.47),23,.024,.55),
    ("glass","Glazing • aqua reflective","56A7B5","74C6CE",(.14,.22),10,.002,.18),
    ("glass_dark","Glazing • polar tint","3A7689","5293A1",(.16,.25),9,.002,.22),
    ("brass","Aluminium • warm anodized","9F6034","F3BC79",(.25,.46),20,.020,.62),
    ("mist","Ceramic enamel • ivory","B6BFBC","EDF3DC",(.29,.50),22,.018,.25),
    ("brick","Pressed brick • iron oxide","945744","C78060",(.51,.78),22,.048),
    ("steel","Zinc • galvanized","657F84","A9BEC1",(.31,.55),26,.022,.64),
    ("yellow","Safety paint • goldenrod","C8892F","F4C35D",(.36,.53),20,.023,.18),
    ("lamp","Lantern • amber diffuser","F9AC48","FFDFAB",(.26,.51),17,.018,0,.34),
):
    material(*args)


def finish(name, bm, materials, where, bevel, sub=0):
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    groups[where].objects.link(ob)
    ob.location = origin
    for m in materials:
        mesh.materials.append(M[m])
    if sub:
        for f in mesh.polygons:
            f.use_smooth = True
        sd = ob.modifiers.new("Curvature • support-loop Subdivision", "SUBSURF")
        sd.levels = sd.render_levels = min(1, sub)
    else:
        mod = ob.modifiers.new("Manufactured edge radius", "BEVEL")
        mod.width, mod.segments = bevel, 2
        mod.limit_method = "ANGLE"
        mod.harden_normals = True
    return ob


def prism(name, outline, delta, material_key, where="detail", edge=.035, cut=False):
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new(p) for p in outline])
    made = bmesh.ops.extrude_face_region(bm, geom=[face])
    vertices = [v for v in made["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=delta, verts=vertices)
    if cut:
        # Longitudinal loop cut through the continuous profile.
        bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], dist=.00001,
                              plane_co=Vector(outline[0])+Vector(delta)*.5, plane_no=delta)
    return finish(name, bm, [material_key], where, edge)


def footprint(x, y, w, d, z, clip=.14):
    a, b = w / 2, d / 2
    return [(x+px,y+py,z) for px,py in (
        (-a+clip,-b),(a-clip,-b),(a,-b+clip),(a,b-clip),
        (a-clip,b),(-a+clip,b),(-a,b-clip),(-a,-b+clip))]


def slab(name, x, y, w, d, z, h, mat, where="detail", edge=.035, clip=.12):
    return prism(name, footprint(x,y,w,d,z,min(clip,w*.23,d*.23)), (0,0,h), mat, where, edge)


def panel(name, at, width, height, side, frame, infill, lip=.10, depth=.09, sill=False):
    x,y,z = at
    u,v = Vector((1,0,0) if side in ("F","B") else (0,1,0)), Vector((0,0,1))
    normal = Vector({"F":(0,-1,0),"R":(1,0,0),"B":(0,1,0),"L":(-1,0,0)}[side])
    c = Vector(at)+normal*.105
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(c+a*u+b*v-normal*.23) for a,b in (
        (-width/2,-height/2),(width/2,-height/2),(width/2,height/2),(-width/2,height/2))])
    region = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]
    f = next(face for face in region if isinstance(face,bmesh.types.BMFace)
             and all(v in region for v in face.verts))
    bmesh.ops.translate(bm, vec=normal*.23, verts=list(f.verts))
    bmesh.ops.inset_individual(bm, faces=[f], thickness=lip, depth=0, use_even_offset=True)
    ret = bmesh.ops.extrude_discrete_faces(bm, faces=[f])
    inset = ret["faces"][0]
    bmesh.ops.translate(bm, vec=-depth*normal, verts=list(inset.verts))
    inset.material_index = 1
    ob = finish(name,bm,[frame,infill],"detail",.016)
    if sill:
        p = c - height*.53*v
        prism(name+" • projecting sill",[p + a*u + b*v for a,b in (
            (-width*.55,-.04),(width*.55,-.04),(width*.55,.045),(-width*.55,.045))],
            normal*.16,"stone",edge=.024)
    return ob


def tube(name, points, radius, mat, where="detail", smooth=True):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions, data.resolution_u = "3D", 8
    data.bevel_depth, data.bevel_resolution, data.use_fill_caps = radius, 2, True
    sp = data.splines.new("BEZIER" if smooth else "POLY")
    if smooth:
        sp.bezier_points.add(len(points)-1)
        for b,p in zip(sp.bezier_points,points):
            b.co = p
            b.handle_left_type = b.handle_right_type = "AUTO"
    else:
        sp.points.add(len(points)-1)
        for b,p in zip(sp.points,points):
            b.co = (*p,1)
    ob = bpy.data.objects.new(name,data)
    groups[where].objects.link(ob)
    ob.location = origin
    data.materials.append(M[mat])
    return ob


def turning(name, x, y, profile, mat, where="roof", hollow=False, lobes=0):
    bm = bmesh.new()
    count = 16
    rings = [[bm.verts.new((x+r*(1+lobes*math.sin(j*1.57+k*.64))*math.cos(j*math.tau/count),
                            y+r*(1+lobes*math.sin(j*1.57+k*.64))*math.sin(j*math.tau/count),z))
              for j in range(count)] for k,(z,r) in enumerate(profile)]
    for a,b in zip(rings,rings[1:]+([rings[0]] if hollow else [])):
        for j in range(count):
            k = (j+1)%count
            bm.faces.new((a[j],a[k],b[k],b[j]))
    if not hollow:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return finish(name,bm,[mat],where,.02,2)


def rail(name,x0,x1,y,z,mat="ink"):
    tube(name+" • return handrail",[(x0,y+.24,z+.55),(x0,y,z+.55),(x1,y,z+.55),(x1,y+.24,z+.55)],.038,mat,smooth=False)
    tube(name+" • lower rail",[(x0,y,z+.19),(x1,y,z+.19)],.022,mat,smooth=False)
    n = max(2, round((x1-x0)/.30))
    for j in range(n+1):
        x=x0+(x1-x0)*j/n
        tube(name+f" • baluster {j+1:02}",[(x,y,z),(x,y,z+.55)],.021,mat,smooth=False)


def shrub(name,x,y,z,s=.35,mat="leaf"):
    return turning(name,x,y,[(z+h*s,r*s) for h,r in ((0,.24),(.20,.71),(.58,1),(.96,.75),(1.21,.25))],
                   mat,"site",lobes=.17)


def site(top):
    slab("Chamfered city tile • stone foundation",0,0,7.5,7.5,-.31,.22,"slate","site",.075,.40)
    slab("Chamfered city tile • finished surface",0,0,7.42,7.42,-.12,.14,top,"site",.045,.38)
