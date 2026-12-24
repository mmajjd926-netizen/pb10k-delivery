"""Power bank exploded view. blender -b --factory-startup -P build.py -- out.blend"""
import bpy, sys, math, random
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index('--')+1]
MM = 0.001; FPS = 24; END = 576
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.name = 'PB10K'
S.unit_settings.system = 'METRIC'; S.unit_settings.scale_length = 1.0; S.unit_settings.length_unit = 'MILLIMETERS'
S.render.fps = FPS; S.frame_start = 1; S.frame_end = END

def col(name, parent=None):
    c = bpy.data.collections.new(name); (parent or S.collection).children.link(c); return c
C_PROD = col('PROD_PowerBank'); C_RIG = col('RIG'); C_CAM = col('CAMERAS'); C_LGT = col('LIGHTS'); C_TMP = col('TMP')

# ---------- materials ----------
def mat(name, color, metal=0.0, rough=0.4, bump=0.0, scale=900, coat=0.0, emit=None):
    m = bpy.data.materials.new('MAT_'+name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; nt = m.node_tree
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 0
    if bump:
        t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 2
        c = nt.nodes.new('ShaderNodeTexCoord'); bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.0001
        nt.links.new(c.outputs['Object'], t.inputs['Vector']); nt.links.new(t.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
M_SHELL = mat('AnodizedTeal', (0.012, 0.085, 0.115), 0.85, 0.34, 0.12, 2600)
M_INNER = mat('ShellInner', (0.05, 0.06, 0.07), 0.2, 0.6)
M_FRAME = mat('OrangePC', (0.85, 0.16, 0.02), 0.0, 0.42, 0.05, 1800)
M_CELL = mat('PouchFoil', (0.72, 0.73, 0.75), 0.9, 0.3, 0.35, 260)
M_LABEL = mat('LabelBlue', (0.03, 0.16, 0.42), 0.0, 0.45)
M_WHITE = mat('PrintWhite', (0.85, 0.86, 0.87), 0.0, 0.5)
M_FOAM = mat('FoamGrey', (0.07, 0.075, 0.08), 0.0, 0.95, 0.6, 1500)
M_GRAPH = mat('Graphite', (0.045, 0.045, 0.05), 0.55, 0.38, 0.1, 700)
M_PCB = mat('SolderMask', (0.004, 0.06, 0.035), 0.0, 0.32, coat=0.5)
M_TRACE = mat('MaskedTrace', (0.012, 0.14, 0.075), 0.1, 0.3, coat=0.5)
M_GOLD = mat('GoldPad', (0.95, 0.62, 0.22), 1.0, 0.25)
M_COPPER = mat('CopperLitz', (0.86, 0.32, 0.13), 1.0, 0.28)
M_STEEL = mat('Steel', (0.6, 0.61, 0.63), 1.0, 0.25)
M_NICKEL = mat('MagnetNickel', (0.55, 0.55, 0.57), 1.0, 0.2)
M_BLACK = mat('ICBlack', (0.012, 0.012, 0.014), 0.0, 0.45)
M_FERR = mat('Ferrite', (0.028, 0.026, 0.028), 0.1, 0.6)
M_TAN = mat('MLCC', (0.42, 0.26, 0.13), 0.0, 0.4)
M_TAPE = mat('KaptonTape', (0.75, 0.36, 0.03), 0.0, 0.25, coat=0.4)
M_LED = mat('LED', (0.75, 0.85, 0.9), 0.0, 0.3, emit=(0.35, 0.85, 1.0))

# ---------- mesh helpers (mm in, metres out) ----------
def add(name, verts, faces, m, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([Vector(v)*MM for v in verts], [], faces); me.update()
    o = bpy.data.objects.new(name, me); C_PROD.objects.link(o)
    for x in (m if isinstance(m, (list, tuple)) else [m]): me.materials.append(x)
    bpy.context.view_layer.objects.active = o
    return o
def outline(w, d, r, seg=10):
    p = []
    for cx, cy, a0 in ((w/2-r, d/2-r, 0), (-w/2+r, d/2-r, 90), (-w/2+r, -d/2+r, 180), (w/2-r, -d/2+r, 270)):
        for i in range(seg+1):
            a = math.radians(a0+90*i/seg); p.append((cx+r*math.cos(a), cy+r*math.sin(a)))
    return p
def apply(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data; o.modifiers.clear(); o.data = me; me.name = o.name; bpy.data.meshes.remove(old)
def smooth(o, ang=35):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(ang))
def prism(name, w, d, r, z0, z1, m, at=(0, 0), bevel=0.0, seg=10, bseg=3):
    p = outline(w, d, r, seg); n = len(p)
    v = [(x+at[0], y+at[1], z0) for x, y in p]+[(x+at[0], y+at[1], z1) for x, y in p]
    f = [tuple(range(n))[::-1], tuple(range(n, 2*n))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
    o = add(name, v, f, m)
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel*MM; b.segments = bseg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(50); apply(o)
    smooth(o); return o
def cyl(name, r, z0, z1, m, at=(0, 0), seg=32, bevel=0, axis='Z', pos=None):
    v = [(r*math.cos(2*math.pi*i/seg), r*math.sin(2*math.pi*i/seg), z) for z in (z0, z1) for i in range(seg)]
    if axis == 'X': v = [(z, x, y) for x, y, z in v]
    if axis == 'Y': v = [(y, z, x) for x, y, z in v]
    ox, oy, oz = pos or (at[0], at[1], 0); v = [(x+ox, y+oy, z+oz) for x, y, z in v]
    f = [tuple(range(seg))[::-1], tuple(range(seg, 2*seg))]+[(i, (i+1) % seg, seg+(i+1) % seg, seg+i) for i in range(seg)]
    o = add(name, v, f, m)
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel*MM; b.segments = 2; b.limit_method = 'ANGLE'; apply(o)
    smooth(o); return o
def cut(o, *cutters):
    for c in cutters:
        b = o.modifiers.new('cut', 'BOOLEAN'); b.object = c; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; apply(o)
        me = c.data; bpy.data.objects.remove(c); bpy.data.meshes.remove(me)
    smooth(o); return o
def box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.0, r=0.05):
    return prism(name, x1-x0, y1-y0, min(r, (x1-x0)/2.01, (y1-y0)/2.01), z0, z1, m, ((x0+x1)/2, (y0+y1)/2), bevel, 1 if r <= 0.05 else 4, 2)
def slot_x(name, y, z, w, h, r, x0, x1, m):          # rounded slot prism running along X
    p = outline(w, h, r, 6); n = len(p)
    v = [(x0, a+y, b+z) for a, b in p]+[(x1, a+y, b+z) for a, b in p]
    f = [tuple(range(n))[::-1], tuple(range(n, 2*n))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
    return add(name, v, f, m)
def text(name, body, size, x, y, z, m, align='LEFT', depth=0.04, rot=0):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size*MM; cu.extrude = depth*MM; cu.align_x = align; cu.align_y = 'CENTER'
    o = bpy.data.objects.new(name, cu); C_PROD.objects.link(o)
    o.matrix_world = Matrix.Translation(Vector((x, y, z))*MM) @ Matrix.Rotation(rot, 4, 'Z')
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    n = bpy.data.objects.new(name, me); C_PROD.objects.link(n); me.materials.clear(); me.materials.append(m); return n

L = {}                                               # layer -> objects
def lay(k, *o): L.setdefault(k, []).extend(o)
W, D, R = 145, 68, 11
# ---------- shells ----------
def ports(z_off=0):
    return [slot_x('c1', -15, 6.9, 9.6, 3.8, 1.85, 60, 80, M_INNER), slot_x('c2', 15, 6.9, 9.6, 3.8, 1.85, 60, 80, M_INNER),
            slot_x('c3', 0, 8.1, 13.8, 6.2, 0.6, 60, 80, M_INNER)]
def shell(name, z0, z1, up):
    o = prism(name, W, D, R, z0, z1, [M_SHELL, M_INNER], bevel=0, seg=16)
    b = o.modifiers.new('bev', 'BEVEL'); b.width = 2.6*MM; b.segments = 6; b.limit_method = 'VGROUP'
    vg = o.vertex_groups.new(name='edge'); vg.add([v.index for v in o.data.vertices if abs(v.co.z-(z1 if up else z0)*MM) < 1e-7], 1, 'REPLACE')
    b.vertex_group = 'edge'; apply(o); o.vertex_groups.clear()
    inner = prism('inner', W-3.2, D-3.2, R-1.6, (z0-1 if up else z0+1.6), (z1-1.6 if up else z1+1), M_INNER, seg=16)
    cut(o, inner, *ports())
    lim = 1.55*MM                                    # inner faces get the inner material
    for p in o.data.polygons:
        c = p.center; out = abs(c.x) > (W/2-1.5)*MM or abs(c.y) > (D/2-1.5)*MM or (c.z > (z1-1.5)*MM if up else c.z < (z0+1.5)*MM)
        r = math.hypot(max(abs(c.x)-(W/2-R)*MM, 0), max(abs(c.y)-(D/2-R)*MM, 0))
        if r > (R-0.9)*MM: out = True
        p.material_index = 0 if out else 1
    return o
bot = shell('Shell_Bottom', 0, 8, False); top = shell('Shell_Top', 8.05, 16, True)
SX, SY = 60, 25
holes = [cyl('h', 1.7, -1, 3, M_INNER, (x, y)) for x in (-SX, SX) for y in (-SY, SY)]
cut(bot, *holes)
bosses = []
for x in (-SX, SX):
    for y in (-SY, SY):
        b = cyl('Boss', 3.0, 8.6, 14.4, M_INNER, (x, y), bevel=0.2); cut(b, cyl('h', 1.2, 8, 13, M_INNER, (x, y))); bosses.append(b)
lay('bottom', bot); lay('top', top, *bosses)
cut(top, *[cyl('h', 0.95, 13, 18, M_INNER, (50+i*4.2, -22), 20) for i in range(4)])
leds = [cyl(f'LED_{i+1}', 0.9, 13.8, 15.95, M_LED.copy(), (50+i*4.2, -22), 20) for i in range(4)]
for i, o in enumerate(leds): o.data.materials[0].name = f'MAT_LED_{i+1}'
lay('top', *leds, text('Print_Name', 'PB10K', 9, 14, 17, 16.0, M_WHITE), text('Print_Cap', '10000 mAh   22.5 W', 3.4, 14.4, 9.5, 16.0, M_WHITE))
ring = cyl('Print_Ring', 27.5, 15.98, 16.03, M_WHITE, (-20, 0), 96); cut(ring, cyl('h', 27.1, 15, 17, M_WHITE, (-20, 0), 96))
for o in L['top']:
    if o.name in ('Print_Name', 'Print_Cap'): o.location = (0, 0, 0)
lay('top', ring)
btn = prism('Button', 12, 1.6, 0.75, 10.2, 12.6, M_FRAME, (45, -D/2-0.1), 0.3); lay('top', btn)
# ---------- screws ----------
for i, (x, y) in enumerate([(a, b) for a in (-SX, SX) for b in (-SY, SY)]):
    h = cyl('ScrewHead', 1.6, 0.1, 1.5, M_STEEL, (x, y), 28, 0.15); cut(h, box('x1', x-1, x+1, y-.22, y+.22, -1, .8, M_STEEL), box('x2', x-.22, x+.22, y-1, y+1, -1, .8, M_STEEL))
    s = cyl('ScrewShaft', 0.85, 1.4, 9.5, M_STEEL, (x, y), 20)
    v, f = [], []; N = 14*11                         # helical thread ridge
    for k in range(N):
        a = 2*math.pi*k/14; z = 1.9+7*k/N
        for rr, dz in ((.83, -.22), (1.12, 0), (.83, .22)): v.append((x+rr*math.cos(a), y+rr*math.sin(a), z+dz))
        if k: b = 3*k; f += [(b-3, b, b+1, b-2), (b-2, b+1, b+2, b-1)]
    lay(f'screw{i+1}', h, s, add('ScrewThread', v, f, M_STEEL))
# ---------- foam, frame, cells ----------
foam = prism('Foam_Pad', 90, 60, 4, 1.7, 2.2, M_FOAM, (-8.5, 0)); lay('foam', foam)
fr = prism('Mid_Frame', 140.6, 63.6, 9.0, 2.3, 8.5, M_FRAME, bevel=0.25, seg=12)
cut(fr, prism('i1', 106.5, 60.8, 6, 0, 12, M_FRAME, (-15.6, 0)), prism('i2', 29, 60.8, 3, 0, 12, M_FRAME, (54.5, 0)), box('i3', 57, 80, -40, 40, 0, 12, M_FRAME),
    *[cyl('h', 3.4, 0, 12, M_FRAME, (x, y)) for x in (SX,) for y in (-SY, SY)])
lay('frame', fr)
for k, y in (('cellA', -15.1), ('cellB', 15.1)):
    c = prism(k.capitalize(), 86, 28.6, 2.6, 2.6, 8.0, M_CELL, (-10, y), 1.1, 6, 4)
    seal = box(k+'_Seal', 33, 35.6, y-13.5, y+13.5, 5.1, 5.5, M_CELL)
    tp = box(k+'_Tape', 31.8, 33.6, y-14.0, y+14.0, 2.7, 8.03, M_TAPE)
    t1 = box(k+'_TabP', 35.2, 37.3, y-8, y-4, 5.22, 5.38, M_NICKEL); t2 = box(k+'_TabN', 35.2, 37.3, y+4, y+8, 5.22, 5.38, M_COPPER)
    lb = prism(k+'_Label', 66, 21, 1.5, 8.0, 8.05, M_LABEL, (-15, y))
    lay(k, c, seal, tp, t1, t2, lb, text(k+'_T1', 'Li-Po 5000 mAh', 5.2, -45, y+4, 8.06, M_WHITE), text(k+'_T2', '3.85 V   19.25 Wh', 3.6, -45, y-3.6, 8.06, M_WHITE), text(k+'_T3', '+  -', 7, 7, y, 8.06, M_WHITE))
# ---------- PCB ----------
pcb = prism('PCB', 28, 59, 2, 4.0, 5.0, M_PCB, (55, 0), 0.08, 6); P = [pcb]
cut(pcb, *[cyl('h', 3.3, 3, 6, M_PCB, (SX, y)) for y in (-SY, SY)])
z = 5.0
def smd(n, x, y, w, d, h, m, ends=True):
    b = box(n, x-w/2, x+w/2, y-d/2, y+d/2, z, z+h, m, 0.05); P.append(b)
    if ends: P.extend([box(n+'_e1', x-w/2-.18, x-w/2+.22, y-d/2-.02, y+d/2+.02, z, z+h+.02, M_STEEL), box(n+'_e2', x+w/2-.22, x+w/2+.18, y-d/2-.02, y+d/2+.02, z, z+h+.02, M_STEEL)])
def ic(n, x, y, s, h, label):
    P.append(box(n, x-s/2, x+s/2, y-s/2, y+s/2, z+.08, z+h, M_BLACK, 0.08))
    k = int(s/0.9)
    for i in range(k):
        o = (i-(k-1)/2)*0.8
        P.append(box(n+'_pin', x-s/2-.35, x+s/2+.35, y+o-.16, y+o+.16, z, z+.12, M_STEEL)); P.append(box(n+'_pin', x+o-.16, x+o+.16, y-s/2-.35, y+s/2+.35, z, z+.12, M_STEEL))
    P.append(text(n+'_txt', label, s*.2, x, y, z+h+.01, M_WHITE, 'CENTER', .01)); P.append(cyl(n+'_dot', .22, z+h, z+h+.02, M_WHITE, (x-s*.36, y+s*.36), 12))
ic('IC_PowerMCU', 48, 0, 6.0, 1.0, 'PM5210'); ic('IC_PD', 49, 15, 4.4, .9, 'PD30'); ic('IC_Protect', 48.5, -14, 4.0, .9, 'BP2S')
def inductor(n, x, y, s=5.4, h=2.6):
    P.append(box(n, x-s/2, x+s/2, y-s/2, y+s/2, z, z+h, M_FERR, 0.35, 0.8)); P.append(box(n+'_e', x-s/2-.1, x+s/2+.1, y-1.2, y+1.2, z, z+.5, M_STEEL)); P.append(text(n+'_t', '2R2', 1.7, x, y, z+h+.01, M_WHITE, 'CENTER', .01))
inductor('Inductor_1', 45.5, 23.5); inductor('Inductor_2', 45.5, -23)
for i in range(26):
    x = 43+random.random()*10.5; y = random.choice([-19, -9, 8, 19.6])+random.uniform(-1.6, 1.6)
    if any((abs(x-a) < 1.35 and abs(y-b) < .85) for a, b in getattr(smd, 'used', [])): continue
    if (abs(y-15) < 3.4 and abs(x-49) < 3.4+.6) or (abs(y+14) < 3.2 and abs(x-48.5) < 3.4) or (abs(y) < 4.2 and abs(x-48) < 4.4) or (abs(abs(y)-23.2) < 3.6 and abs(x-45.5) < 3.9): continue
    smd.used = getattr(smd, 'used', [])+[(x, y)]; smd(f'C{i+1}', x, y, 1.6, .8, .75, M_TAN if i % 3 else M_BLACK)
for i in range(34):                                  # traces with 45 degree jogs, pads, vias
    y = -27+i*1.62; x0 = 42; x1 = 56+random.random()*9; xm = 46+random.random()*6; j = random.choice([-1.1, 1.1, 0]); w = .16
    if abs(abs(y)-25) < 4: x1 = min(x1, 54)
    q = [(x0, y), (xm, y), (xm+abs(j), y+j), (x1, y+j)]; v = []; f = []
    for a, b in q: v += [(a, b-w, z+.015), (a, b+w, z+.015)]
    for a in range(3): f.append((2*a, 2*a+2, 2*a+3, 2*a+1))
    P.append(add('Trace', v, f, M_TRACE)); P.append(cyl('Via', .32, z, z+.03, M_GOLD, (x1, y+j), 12))
for y in (-23.1, -7.1, 7.1, 23.1): P.append(box('BatPad', 41.4, 43, y-1.6, y+1.6, z, z+.05, M_GOLD))
def usb(n, y, zc, w, h, r, depth, a):
    x1 = 69.6; o = slot_x(n, y, zc, w, h, r, x1-depth, x1, M_STEEL); cut(o, slot_x('i', y, zc, w-.7, h-.7, max(r-.35, .1), x1-depth+1, x1+1, M_STEEL)); P.append(o)
    P.append(box(n+'_tongue', x1-depth+.8, x1-1, y-w*.36, y+w*.36, zc+a-.35, zc+a+.35, M_BLACK)); k = 8 if w < 10 else 4
    for i in range(k): P.append(box(n+'_c', x1-depth*.62, x1-1.3, y+(i-(k-1)/2)*w*.62/(k-1)-w*.022, y+(i-(k-1)/2)*w*.62/(k-1)+w*.022, zc+a+.33, zc+a+.39, M_GOLD))
usb('USB_C_1', -15, 6.75, 8.94, 3.2, 1.55, 7.4, 0); usb('USB_C_2', 15, 6.75, 8.94, 3.2, 1.55, 7.4, 0); usb('USB_A', 0, 8.05, 13.1, 5.6, .45, 13.8, .9)
lay('pcb', *P)
# ---------- graphite, ferrite, coil, magnets ----------
lay('graphite', prism('Graphite_Sheet', 88, 59, 4, 8.65, 8.8, M_GRAPH, (-9, 0)))
CX = -20
fe = cyl('Ferrite_Disc', 24.5, 9.0, 9.6, M_FERR, (CX, 0), 72, .1); T = []
n = 11*48; r0, r1 = 9.5, 21.8; cu = []
for t in range(2):                                   # bifilar litz spiral, real tube geometry
    v, f = [], []; K = 10
    for i in range(n+1):
        a = 2*math.pi*i/48; r = r0+(r1-r0)*i/n+t*.56; rx = .26
        for k in range(K):
            b = 2*math.pi*k/K; v.append((CX+(r+rx*math.cos(b))*math.cos(a), (r+rx*math.cos(b))*math.sin(a), 9.93+.3*math.sin(b)))
        if i:
            for k in range(K): f.append(((i-1)*K+k, i*K+k, i*K+(k+1) % K, (i-1)*K+(k+1) % K))
    o = add(f'Coil_{t+1}', v, f, M_COPPER); smooth(o, 60); cu.append(o)
lay('coil', fe, *cu, box('Coil_LeadA', CX+22, 41, -1.6, -.9, 9.65, 9.95, M_COPPER), box('Coil_LeadB', CX+22, 41, .5, 1.2, 9.65, 9.95, M_COPPER))
mg = []
for i in range(18):
    if i == 0: continue
    a0, a1 = [2*math.pi*(i+q)/18 for q in (-.46, .46)]; v = []; f = []; K = 6
    for zz in (9.0, 10.6):
        for rr in (26.0, 29.4):
            for k in range(K+1): a = a0+(a1-a0)*k/K; v.append((CX+rr*math.cos(a), rr*math.sin(a), zz))
    q = K+1
    for k in range(K): f += [(k, k+1, q+k+1, q+k), (2*q+k, 3*q+k, 3*q+k+1, 2*q+k+1), (k, 2*q+k, 2*q+k+1, k+1), (q+k, q+k+1, 3*q+k+1, 3*q+k)]
    f += [(0, q, 3*q, 2*q), (K, 2*q+K, 3*q+K, q+K)]
    o = add(f'Magnet_{i:02d}', v, f, M_NICKEL); b = o.modifiers.new('b', 'BEVEL'); b.width = .15*MM; b.segments = 2; b.limit_method = 'ANGLE'; apply(o); smooth(o); mg.append(o)
lay('magnets', *mg)

# ---------- join parts of each layer, then rig: one bone per layer ----------
bpy.data.collections.remove(C_TMP)
J = {}
for k, os_ in L.items():
    keep = [o for o in os_ if o.name.startswith('LED_')]; os_ = [o for o in os_ if o not in keep]
    bpy.ops.object.select_all(action='DESELECT')
    for o in os_: o.select_set(True)
    bpy.context.view_layer.objects.active = os_[0]
    if len(os_) > 1: bpy.ops.object.join()
    os_[0].name = 'PRT_'+k; os_[0].data.name = 'PRT_'+k; J[k] = [os_[0]]+keep
ad = bpy.data.armatures.new('RIG_PowerBank'); rig = bpy.data.objects.new('RIG_PowerBank', ad); C_RIG.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
root = ad.edit_bones.new('root'); root.head = (0, 0, 8*MM); root.tail = (0, 0, 28*MM)
for k in J:
    b = ad.edit_bones.new(k); g = (0, 0)
    if k.startswith('screw'): i = int(k[-1])-1; g = [(a, c) for a in (-SX, SX) for c in (-SY, SY)][i]
    b.head = (g[0]*MM, g[1]*MM, 8*MM); b.tail = (g[0]*MM, g[1]*MM, 20*MM); b.parent = root
bpy.ops.object.mode_set(mode='OBJECT'); ad.display_type = 'STICK'; bpy.context.view_layer.update()
for k, os_ in J.items():
    for o in os_:
        o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = k
        o.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones[k].matrix @ Matrix.Translation((0, ad.bones[k].length, 0))).inverted()

# ---------- animation (bone local Y = world up) ----------
# shots: 1 hero 1-120, 2 explode 121-312, 3 detail 313-432, 4 reassemble 433-576
UP = {'screw': -62, 'bottom': -40, 'foam': -24, 'frame': -8, 'cellA': 14, 'cellB': 14, 'pcb': 14, 'graphite': 36, 'coil': 52, 'magnets': 66, 'top': 88}
order_out = ['screw', 'top', 'magnets', 'coil', 'graphite', 'bottom', 'foam', 'pcb', 'cellA', 'cellB', 'frame']
order_in = ['frame', 'cellA', 'cellB', 'pcb', 'foam', 'graphite', 'coil', 'magnets', 'bottom', 'top', 'screw']
def key(o, path, f, val, idx=None):
    if idx is None: setattr(o, path, val); o.keyframe_insert(path, frame=f)
    else: getattr(o, path)[idx] = val; o.keyframe_insert(path, index=idx, frame=f)
def side(k): return {'cellA': (0, -9), 'cellB': (0, 9), 'pcb': (20, 0)}.get(k, (0, 0))
for k in J:
    pb = rig.pose.bones[k]; pb.rotation_mode = 'XYZ'; kk = 'screw' if k.startswith('screw') else k
    inv = ad.bones[k].matrix_local.to_3x3().inverted()
    a = 138+order_out.index(kk)*11; b = 446+order_in.index(kk)*7
    sx, sy = side(kk); far = inv @ Vector((sx*MM, sy*MM, UP[kk]*MM)); zero = Vector((0, 0, 0))
    lift = inv @ Vector((0, 0, UP[kk]*.62*MM))         # rise clear of the frame first, then move sideways
    mid1 = [(a+20, lift)] if sx or sy else []; mid2 = [(b+20, lift)] if sx or sy else []
    for f, v in [(a, zero)]+mid1+[(a+44, far), (432, far*1.03), (b, far*1.03)]+mid2+[(b+36, zero)]: key(pb, 'location', f, v)
    if kk == 'screw':
        for f, v in ((a, 0), (a+40, math.radians(-1080)), (b, math.radians(-1080)), (b+36, 0)): key(pb, 'rotation_euler', f, v, 1)
rb = rig.pose.bones['root']; rb.rotation_mode = 'XYZ'
for f, v in ((1, -24), (120, 6), (121, -30), (312, 8), (313, 2), (432, 16), (433, 8), (576, 384-26)): key(rb, 'rotation_euler', f, math.radians(v), 1)
for i, o in enumerate(leds):
    s = bpy.data.materials[f'MAT_LED_{i+1}'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f, v in ((1, 0), (62+i*8, 0), (66+i*8, 9), (128, 9), (134, 0), (536+i*5, 0), (540+i*5, 9)): s.default_value = v; s.keyframe_insert('default_value', frame=f)

# ---------- cameras ----------
def cam(n, lens, f0, f1, p0, p1, t0, t1, fst):
    tg = bpy.data.objects.new(f'TGT_{n}', None); tg.empty_display_size = .005; C_CAM.objects.link(tg)
    c = bpy.data.objects.new(f'CAM_{n}', bpy.data.cameras.new(f'CAM_{n}')); C_CAM.objects.link(c)
    c.data.lens = lens; c.data.clip_start = .005; c.data.clip_end = 20; c.data.dof.use_dof = True; c.data.dof.focus_object = tg; c.data.dof.aperture_fstop = fst
    q = c.constraints.new('TRACK_TO'); q.target = tg; q.track_axis = 'TRACK_NEGATIVE_Z'; q.up_axis = 'UP_Y'
    for f, p, t in ((f0, p0, t0), (f1, p1, t1)): key(c, 'location', f, Vector(p)*MM); key(tg, 'location', f, Vector(t)*MM)
    m = S.timeline_markers.new(n, frame=f0); m.camera = c; return c
c1 = cam('SH010_Hero', 70, 1, 120, (150, -330, 190), (215, -290, 120), (0, 0, 8), (4, 0, 8), 11)
cam('SH020_Explode', 60, 121, 215, (172, -485, 196), (215, -545, 215), (0, 0, 0), (4, 0, 24), 16)
cam('SH030_Detail', 85, 313, 432, (190, -205, 175), (55, -235, 190), (52, 0, 25), (-20, 0, 52), 14)
c4 = cam('SH040_Reassemble', 55, 433, 576, (-215, -700, 262), (150, -335, 166), (0, 0, 24), (0, 0, 8), 14)
key(c4, 'location', 528, Vector((140, -520, 216))*MM)   # stay wide until the lid is down, then push in
S.camera = c1
for ac in bpy.data.actions:
    for fc in ac.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
        if 'root' in fc.data_path or ac.name.startswith(('CAM_', 'TGT_')):
            for kp in fc.keyframe_points: kp.interpolation = 'SINE' if 'root' not in fc.data_path else 'BEZIER'; kp.easing = 'EASE_IN_OUT'

# ---------- lights + world ----------
def area(n, loc, sz, sy, power, c, tgt=(0, 0, 20)):
    d = bpy.data.lights.new(n, 'AREA'); d.shape = 'RECTANGLE'; d.size = sz*MM; d.size_y = sy*MM; d.energy = power; d.color = c
    o = bpy.data.objects.new(n, d); C_LGT.objects.link(o); o.location = Vector(loc)*MM
    o.rotation_euler = (Vector(tgt)*MM-o.location).to_track_quat('-Z', 'Y').to_euler(); return o
area('LGT_Key', (-420, -380, 560), 420, 300, 9, (1, .96, .9)); area('LGT_Fill', (560, -420, 260), 380, 380, 3.2, (.85, .93, 1))
area('LGT_Rim', (80, 560, 380), 600, 160, 9, (.9, .96, 1)); area('LGT_Under', (0, -160, -420), 420, 300, 1.6, (1, .9, .82))
sw = area('LGT_Sweep', (-520, 60, 330), 70, 420, 5, (1, 1, 1), (-520, 0, 0))
for f, x in ((1, -420), (100, 420), (520, -420), (576, 380)): key(sw, 'location', f, x*MM, 0)
w = bpy.data.worlds.new('WLD_Studio'); S.world = w; w.use_nodes = True; nt = w.node_tree; N = nt.nodes
bg = N['Background']; bg.inputs[0].default_value = (.55, .6, .66, 1); bg.inputs[1].default_value = .55
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (-.5*1.5, -.52*1.5, 0); mp.inputs['Scale'].default_value = (1.5, 1.5, 0)
gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'QUADRATIC_SPHERE'; rp = N.new('ShaderNodeValToRGB')
rp.color_ramp.elements[0].color = (.20, .27, .33, 1); rp.color_ramp.elements[1].color = (.83, .87, .9, 1); rp.color_ramp.elements[1].position = .85
b2 = N.new('ShaderNodeBackground'); lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixShader')
K = nt.links.new
K(tc.outputs['Window'], mp.inputs['Vector']); K(mp.outputs['Vector'], gr.inputs['Vector']); K(gr.outputs['Fac'], rp.inputs['Fac']); K(rp.outputs['Color'], b2.inputs['Color'])
K(lp.outputs['Is Camera Ray'], mx.inputs['Fac']); K(bg.outputs[0], mx.inputs[1]); K(b2.outputs[0], mx.inputs[2]); K(mx.outputs[0], N['World Output'].inputs['Surface'])

# ---------- render settings ----------
r = S.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
cy = S.cycles; cy.device = 'CPU'; cy.samples = 24; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'
cy.max_bounces = 5; cy.diffuse_bounces = 2; cy.glossy_bounces = 4; cy.transmission_bounces = 2; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 4
r.use_persistent_data = True; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = 0
r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'DWAA'; r.image_settings.color_mode = 'RGB'
r.filepath = '//../04_render/frame_####'
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('OK objects', len(bpy.data.objects), 'tris', sum(len(p.vertices)-2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons))
