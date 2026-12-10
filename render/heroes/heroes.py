# Три героя в манере трёх каналов. Запуск:
# blender -b --factory-startup --python heroes.py -- <папка> [hypo,miko,zack] [front,q,side,face]
import bpy, bmesh, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
WHICH = (argv[1] if len(argv) > 1 else "hypo,miko,zack").split(",")
VIEWS = (argv[2] if len(argv) > 2 else "front,q,side,face").split(",")
os.makedirs(OUT, exist_ok=True)


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexc(h):
    h = h.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1,)


MATS = {}
AMB = 1.0


def toon(light, shade, thr=0.42, rough=0.0, rim=None, rimw=.7, nscale=22, streak=1.0):
    key = ("t", light, shade, thr, rough, rim, rimw, nscale, streak)
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new("toon_" + light)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    d = N.new("ShaderNodeBsdfDiffuse")
    d.inputs["Color"].default_value = (1, 1, 1, 1)
    s = N.new("ShaderNodeShaderToRGB")
    L.new(d.outputs[0], s.inputs[0])
    bw = N.new("ShaderNodeRGBToBW")
    L.new(s.outputs["Color"], bw.inputs[0])
    fac = bw.outputs[0]
    if rough:
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = nscale
        nz.inputs["Detail"].default_value = 4
        if streak != 1.0:   # вытянутые «мазки»
            tc, mp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (1, 1, streak)
            L.new(tc.outputs["Object"], mp.inputs[0])
            L.new(mp.outputs[0], nz.inputs["Vector"])
        ma = N.new("ShaderNodeMath")
        ma.operation = "MULTIPLY_ADD"
        L.new(nz.outputs["Fac"], ma.inputs[0])
        ma.inputs[1].default_value = rough
        ma.inputs[2].default_value = -rough / 2
        ad = N.new("ShaderNodeMath")
        ad.operation = "ADD"
        L.new(fac, ad.inputs[0])
        L.new(ma.outputs[0], ad.inputs[1])
        fac = ad.outputs[0]
    ramp = N.new("ShaderNodeValToRGB")
    r = ramp.color_ramp
    r.interpolation = "CONSTANT"
    r.elements[0].position = 0
    r.elements[0].color = hexc(shade)
    r.elements[1].position = thr
    r.elements[1].color = hexc(light)
    L.new(fac, ramp.inputs[0])
    em = N.new("ShaderNodeEmission")
    col = ramp.outputs[0]
    if rim:   # светлая кромка внутри контура
        lw, rr, mx = N.new("ShaderNodeLayerWeight"), N.new("ShaderNodeValToRGB"), N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        lw.inputs["Blend"].default_value = .5
        rr.color_ramp.interpolation = "CONSTANT"
        rr.color_ramp.elements[0].color = (0, 0, 0, 1)
        rr.color_ramp.elements[1].position = rimw
        rr.color_ramp.elements[1].color = (1, 1, 1, 1)
        L.new(lw.outputs["Facing"], rr.inputs[0])
        L.new(rr.outputs[0], mx.inputs["Factor"])
        L.new(col, mx.inputs["A"])
        mx.inputs["B"].default_value = hexc(rim)
        col = mx.outputs["Result"]
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    MATS[key] = m
    return m


def flat(col, cull=False):
    key = ("f", col, cull)
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new("flat_" + col)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    em.inputs[0].default_value = hexc(col)
    if cull:   # контур не должен давать тень
        lp, tr, mx = N.new("ShaderNodeLightPath"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader")
        L.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
        L.new(em.outputs[0], mx.inputs[1])
        L.new(tr.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs[0])
        try:
            m.use_transparent_shadow = True
        except Exception:
            pass
    else:
        L.new(em.outputs[0], out.inputs[0])
    m.use_backface_culling = cull
    MATS[key] = m
    return m


def act():
    return bpy.context.view_layer.objects.active


def apply(o):
    for x in bpy.context.selected_objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def finish(o, mat, smooth=True, sub=0):
    o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    if sub:
        md = o.modifiers.new("sub", "SUBSURF")
        md.levels = md.render_levels = sub
    return o


def ell(c, r, mat, seg=40, ring=20, smooth=True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=1, location=c)
    o = act()
    o.scale = r
    apply(o)
    return finish(o, mat, smooth)


def box(c, s, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    o = act()
    o.scale = s
    apply(o)
    finish(o, mat, smooth=False)
    if bevel:
        b = o.modifiers.new("bev", "BEVEL")
        b.width = bevel
        b.segments = 2
    return o


def limb(a, b, r, mat, r2=None, seg=20, caps=True, smooth=True):
    a, b = Vector(a), Vector(b)
    r2 = r if r2 is None else r2
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r2, depth=d.length, location=(a + b) / 2)
    o = act()
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    apply(o)
    parts = [o]
    if caps:
        for p, rr in ((a, r), (b, r2)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(8, seg // 2), radius=rr, location=p)
            parts.append(act())
    for x in bpy.context.selected_objects:
        x.select_set(False)
    for x in parts:
        x.select_set(True)
    bpy.context.view_layer.objects.active = o
    if len(parts) > 1:
        bpy.ops.object.join()
    o = act()
    return finish(o, mat, smooth)


def chain(pts, rads, mat, seg=20):
    return [limb(pts[i], pts[i + 1], rads[i], mat, rads[i + 1], seg) for i in range(len(pts) - 1)]


def lathe(prof, ys, mat, cx=0.0, cy=0.0, seg=40, xs=1.0):
    """prof: [(z, r)] снизу вверх; сечение - эллипс (r*xs, r*ys)."""
    me = bpy.data.meshes.new("lathe")
    V, F = [], []
    for z, r in prof:
        for k in range(seg):
            a = 2 * math.pi * k / seg
            V.append((cx + r * xs * math.cos(a), cy + r * ys * math.sin(a), z))
    n = len(prof)
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            F.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
    V.append((cx, cy, prof[0][0]))
    V.append((cx, cy, prof[-1][0]))
    bi, ti = len(V) - 2, len(V) - 1
    for k in range(seg):
        k2 = (k + 1) % seg
        F.append((bi, k2, k))
        F.append((ti, (n - 1) * seg + k, (n - 1) * seg + k2))
    me.from_pydata(V, [], F)
    me.validate()
    o = bpy.data.objects.new("lathe", me)
    bpy.context.collection.objects.link(o)
    return finish(o, mat)


def outline(o, w, col):
    m = flat(col, cull=True)
    o.data.materials.append(m)
    md = o.modifiers.new("ol", "SOLIDIFY")
    md.thickness = w
    md.offset = 1
    md.use_flip_normals = True
    md.use_rim = False
    md.material_offset = len(o.data.materials) - 1
    return o


def strand(pts, r0, r1, mat, res=12):
    cu = bpy.data.curves.new("strand", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    cu.resolution_u = res
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        bp = sp.bezier_points[i]
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        t = i / (len(pts) - 1)
        bp.radius = r0 + (r1 - r0) * t
    o = bpy.data.objects.new("strand", cu)
    bpy.context.collection.objects.link(o)
    for x in bpy.context.selected_objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH")
    o = act()
    return finish(o, mat)


# ---------- лицо: рисуем прямо по голове-эллипсоиду ----------
class Head:
    def __init__(s, c, r):
        s.c, s.r = Vector(c), Vector(r)

    def p(s, x, z, eps):
        q = 1 - x * x - z * z
        d = Vector((x, -math.sqrt(max(q, 0.0)), z)).normalized()
        return s.c + Vector((d.x * s.r.x, d.y * s.r.y, d.z * s.r.z)) * (1 + eps)


def _mesh(V, F, mat, name="decal"):
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def ellpts(cx, cz, a, b, ang=0.0, n=32, part=1.0, start=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    out = []
    for k in range(n):
        t = start + 2 * math.pi * part * k / n
        x, z = a * math.cos(t), b * math.sin(t)
        out.append((cx + x * ca - z * sa, cz + x * sa + z * ca))
    return out


def dfill(h, pts, col, eps, rings=5):
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    V = [h.p(cx, cz, eps)]
    n = len(pts)
    for k in range(1, rings + 1):
        t = k / rings
        for x, z in pts:
            V.append(h.p(cx + (x - cx) * t, cz + (z - cz) * t, eps))
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for k in range(rings - 1):
        a, b = 1 + k * n, 1 + (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            F.append((a + i, b + i, b + j, a + j))
    return _mesh(V, F, flat(col))


def dline(h, pts, w, col, eps, taper=(0.35, 1.0, 0.35), sub=6):
    # сгладить и уплотнить
    P = []
    for i in range(len(pts) - 1):
        for k in range(sub):
            t = k / sub
            P.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
    P.append(pts[-1])
    V, F = [], []
    n = len(P)
    for i, (x, z) in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, n - 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, tz) or 1
        nx, nz = -tz / ln, tx / ln
        t = i / (n - 1)
        k = taper[0] + (taper[1] - taper[0]) * min(1, 2 * t) if t < .5 else taper[1] + (taper[2] - taper[1]) * (2 * t - 1)
        ww = w * k / 2
        V.append(h.p(x + nx * ww, z + nz * ww, eps))
        V.append(h.p(x - nx * ww, z - nz * ww, eps))
    for i in range(n - 1):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    return _mesh(V, F, flat(col))


def mirror(pts):
    return [(-x, z) for x, z in pts]


# ---------- сцена ----------
def new_scene(bg, floor_light, floor_shade, sun=(50, 0, 30), sun_e=3.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            pass
    sc.view_settings.view_transform = "Standard"
    try:
        sc.eevee.taa_render_samples = 24
    except Exception:
        pass
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = hexc(bg)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    WN, WL = w.node_tree.nodes, w.node_tree.links   # фон виден камере, но почти не светит
    amb = WN.new("ShaderNodeBackground")
    amb.inputs[0].default_value = hexc(bg)
    amb.inputs[1].default_value = AMB
    lp, mx = WN.new("ShaderNodeLightPath"), WN.new("ShaderNodeMixShader")
    WL.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    WL.new(amb.outputs[0], mx.inputs[1])
    WL.new(WN["Background"].outputs[0], mx.inputs[2])
    WL.new(mx.outputs[0], WN["World Output"].inputs[0])
    bpy.ops.object.light_add(type="SUN", rotation=tuple(math.radians(a) for a in sun))
    L = act()
    L.data.energy = sun_e
    L.data.angle = math.radians(3)
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, 0))
    finish(act(), toon(floor_light, floor_shade, thr=0.3), smooth=False)


def shoot(name, H, views, face_c=None, face_h=0.8, res=(900, 1125)):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    cd = bpy.data.cameras.new("cam")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24
    cd.lens = 55
    cam = bpy.data.objects.new("cam", cd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    vf = 2 * math.atan(12 / cd.lens)
    files = []
    for v in views:
        if v == "face":
            tgt, hh, ang, el = Vector(face_c), face_h, -22, 4
        else:
            tgt, hh = Vector((0, 0, H * 0.5)), H * 1.18
            ang, el = {"front": (0, 4), "q": (-35, 8), "side": (-90, 4), "back": (180, 6)}[v]
        dist = (hh / 2) / math.tan(vf / 2)
        a, e = math.radians(ang), math.radians(el)
        pos = tgt + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
        cam.location = pos
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = (tgt - pos).to_track_quat("-Z", "Y")
        f = os.path.join(OUT, f"{name}-{v}.png")
        sc.render.filepath = f
        bpy.ops.render.render(write_still=True)
        files.append(f)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{name}.blend"))
    return files


# ================= 1. hypo: высокий человечек-палочка =================
def build_hypo():
    new_scene("#A9D8F2", "#F3E7C9", "#D9C9A3", sun=(55, 0, 25), sun_e=3.2)
    BL, BLs = "#1C1C22", "#101014"
    blk = toon(BL, BLs, thr=0.3)
    # ноги-палочки и ступни
    for s in (-1, 1):
        limb((s * .075, 0, .05), (s * .075, 0, .80), .021, blk, seg=8, smooth=False)
        box((s * .08, -.035, .028), (.075, .15, .05), blk)
    # шорты
    box((0, 0, .80), (.27, .18, .2), toon("#C8A267", "#A5834C", .3))
    # рубашка горчичная, синий воротник, белый карман
    shirt = toon("#E2A62A", "#BC8418", .3)
    box((0, 0, 1.105), (.31, .19, .45), shirt)
    box((0, 0, 1.32), (.2, .2, .035), toon("#2F3F73", "#222E56", .3))
    box((.075, -.097, 1.18), (.07, .006, .07), toon("#F4F1E8", "#D8D3C6", .3))
    for z in (.95, 1.03, 1.11):   # пуговицы
        box((0, -.098, z), (.018, .006, .018), toon("#7A5410", "#5C3F0B", .3))
    # рукава и руки-палочки (одна рука машет)
    for s in (-1, 1):
        limb((s * .165, 0, 1.28), (s * .215, 0, 1.15), .052, shirt, seg=6, smooth=False)
    limb((-.215, 0, 1.16), (-.235, -.01, .86), .017, blk, seg=8, smooth=False)
    limb((.215, 0, 1.16), (.33, -.02, 1.34), .017, blk, seg=8, smooth=False)
    limb((.33, -.02, 1.34), (.34, -.05, 1.56), .017, blk, seg=8, smooth=False)
    ell((-.237, -.012, .845), (.028, .028, .028), blk, 12, 6)
    ell((.342, -.05, 1.575), (.03, .03, .03), blk, 12, 6)
    # шея и голова
    limb((0, 0, 1.33), (0, 0, 1.40), .03, blk, seg=8)
    h = Head((0, 0, 1.56), (.15, .14, .19))
    ell(h.c, h.r, toon(BL, BLs, thr=.3), 22, 12)
    W, K = "#FFFFFF", "#111114"
    for s in (-1, 1):
        dfill(h, ellpts(s * .27, .2, .27, .33), W, .01)
        dfill(h, ellpts(s * .27 + .06, .17, .1, .13), K, .02)
    dline(h, [(-.14, -.33), (0, -.40), (.14, -.33)], .05, W, .01, taper=(.6, 1, .6))
    # шапка-бини с помпоном
    BN, BNs = "#E8622C", "#BF4A1C"
    bn = toon(BN, BNs, .3)
    cap = ell((0, 0, 1.6), (.162, .152, .185), bn, 22, 12)
    bm = bmesh.new()
    bm.from_mesh(cap.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < .04], context="VERTS")
    bm.to_mesh(cap.data)
    bm.free()
    lathe([(1.615, .166), (1.675, .168)], .94, toon("#F08A57", "#C9643A", .3), seg=22)
    ell((0, 0, 1.79), (.042, .042, .042), toon("#F4F1E8", "#D8D3C6", .3), 12, 6)
    return shoot("hypo", 1.85, VIEWS, face_c=(0, 0, 1.52), face_h=.75)


# ================= 2. miko: белая голова-шар с завитком =================
def build_miko():
    new_scene("#9C8CC2", "#7D72A6", "#5D5486", sun=(50, 0, 35), sun_e=3.0)
    OL, w = "#1D1A2C", .011
    SK, SKs = "#EEEBF8", "#B6B0DA"
    sk = toon(SK, SKs, .3, rough=.03)
    parts = []
    # ноги и ботинки
    for s in (-1, 1):
        parts += chain([(s * .095, 0, .64), (s * .1, -.01, .34), (s * .095, 0, .1)], [.062, .052, .046], sk)
        parts.append(ell((s * .1, -.04, .06), (.07, .12, .065), toon("#73503A", "#4E3627", .42, .1)))
    # шорты
    parts.append(lathe([(.6, .17), (.66, .185), (.8, .19), (.9, .185)], .66, toon("#2E3B6E", "#1E274C", .42, .1)))
    # майка красная с белой полосой
    top = toon("#D9463B", "#A8302A", .42, .12)
    parts.append(lathe([(.86, .175), (.95, .165), (1.05, .175), (1.14, .21), (1.2, .225), (1.25, .2), (1.29, .13)], .62, top))
    parts.append(lathe([(1.0, .176), (1.045, .178)], .64, toon("#F2EFEA", "#CFC8C0", .42), seg=40))
    # плечи, руки, кулаки
    for s in (-1, 1):
        parts += chain([(s * .22, 0, 1.21), (s * .31, -.01, .97), (s * .34, -.06, .74)], [.062, .05, .045], sk)
        parts.append(ell((s * .345, -.07, .68), (.05, .048, .07), sk))
        parts.append(ell((s * .31, -.1, .7), (.02, .02, .03), sk))  # большой палец
    parts.append(limb((0, 0, 1.18), (0, 0, 1.3), .075, sk))
    # голова
    h = Head((0, 0, 1.56), (.34, .32, .35))
    parts.append(ell(h.c, h.r, sk, 48, 24))
    for o in parts:
        outline(o, w, OL)
    outline(parts[-1], .016, OL)
    K = "#16141F"
    for s in (-1, 1):
        dfill(h, ellpts(s * .27, .07, .055, .1), K, .006)
        dfill(h, ellpts(s * .27 - .018, .11, .016, .022), "#FFFFFF", .01)
    # брови сведены - решительный взгляд
    dline(h, [(-.52, .34), (-.33, .3), (-.13, .22)], .075, K, .006, taper=(.5, 1, .8))
    dline(h, mirror([(-.52, .34), (-.33, .3), (-.13, .22)]), .075, K, .006, taper=(.5, 1, .8))
    dline(h, [(-.13, -.3), (0, -.31), (.11, -.29)], .03, K, .006, taper=(.6, 1, .6))
    dfill(h, ellpts(-.48, -.15, .09, .045), "#D9C7EA", .004)
    # завиток на макушке
    pts, cz = [(0, 0, 1.9)], 1.99
    for i in range(1, 15):
        t = i / 14
        a = -math.pi / 2 + t * 1.7 * 2 * math.pi
        rr = .075 * (1 - t) + .014
        pts.append((rr * math.cos(a), 0, cz + rr * math.sin(a)))
    strand(pts, .014, .009, flat(K), res=6)
    return shoot("miko", 1.95, VIEWS, face_c=(0, 0, 1.5), face_h=.95)


# ================= 3. zack: кукла с аниме-глазами =================
def build_zack():
    new_scene("#EADFD2", "#E3D5C4", "#C2B09B", sun=(48, 0, 28), sun_e=3.0)
    OL, w = "#2B2F4C", .006
    SK, SKs = "#F8F3EF", "#CDCDE2"
    sk = toon(SK, SKs, .4)
    parts = []
    for s in (-1, 1):
        parts += chain([(s * .07, 0, .7), (s * .072, -.005, .38), (s * .07, 0, .09)], [.048, .04, .034], sk)
        parts.append(ell((s * .072, -.03, .05), (.052, .095, .048), toon("#F6F6FA", "#C9CADB", .4)))
        parts.append(lathe([(.0, .05), (.022, .052)], 1.75, toon("#8C6BD6", "#6A4DB0", .4), cx=s * .072, cy=-.03, seg=24, xs=1.0))
    # юбка
    parts.append(lathe([(.64, .2), (.72, .17), (.8, .145)], .78, toon("#F28C6B", "#C96A4D", .4)))
    # худи
    hd = toon("#8FCFB4", "#62A48A", .4)
    parts.append(lathe([(.76, .15), (.8, .16), (.95, .15), (1.05, .158), (1.12, .17), (1.155, .13), (1.175, .07)], .72, hd))
    parts.append(lathe([(1.12, .095), (1.15, .115), (1.19, .1)], .9, toon("#A6DCC5", "#74B39A", .4)))
    for s in (-1, 1):
        parts += chain([(s * .16, 0, 1.1), (s * .215, .01, .9), (s * .225, -.03, .76)], [.05, .046, .046], hd)
        parts.append(ell((s * .226, -.035, .71), (.034, .03, .04), sk))
    # шнурки худи
    for s in (-1, 1):
        parts.append(limb((s * .035, -.11, 1.1), (s * .04, -.115, .98), .008, toon("#FFFFFF", "#D2D2DC", .4), seg=8))
    parts.append(limb((0, 0, 1.12), (0, 0, 1.22), .045, sk))
    h = Head((0, 0, 1.43), (.255, .245, .26))
    parts.append(ell(h.c, h.r, sk, 48, 24))
    # волосы
    HR, HRs = "#43305F", "#2C1E42"
    ST, STs = "#FF8FB1", "#D9668A"
    hr, st = toon(HR, HRs, .4), toon(ST, STs, .4)
    cap = ell((0, .012, 1.445), (.275, .27, .285), hr, 48, 24)
    bm = bmesh.new()
    bm.from_mesh(cap.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -.06 and v.co.z < .135 and abs(v.co.x) < .19], context="VERTS")
    bm.to_mesh(cap.data)
    bm.free()
    parts.append(cap)
    parts.append(ell((0, .11, 1.2), (.27, .14, .33), hr))   # длинные волосы сзади
    for i, x in enumerate((-.19, -.11, -.035, .045, .12, .19)):    # чёлка
        parts.append(strand([(x * .8, -.2, 1.66), (x * 1.02, -.255, 1.6), (x * 1.08 + (.02 if x > 0 else -.02), -.262, 1.52)],
                            .055, .008, hr))
    for s in (-1, 1):   # пряди по бокам, по одной розовой
        for j, (dy, m) in enumerate(((-.12, hr), (-.03, st), (.06, hr))):
            x0 = s * (.235 + .01 * j)
            parts.append(strand([(x0, dy, 1.52), (x0 + s * .03, dy - .03, 1.33), (x0 + s * .01, dy - .02, 1.15),
                                 (x0 + s * .04, dy, .98)], .06, .012, m))
    parts.append(ell((.17, -.2, 1.6), (.045, .02, .028), toon("#FFC83D", "#E09E16", .4)))   # заколка
    for o in parts:
        outline(o, w, OL)
    # лицо
    DK = "#2A2238"
    for s in (-1, 1):
        ex, ez = s * .37, -.06
        dfill(h, ellpts(ex, ez, .17, .22), "#FFFFFF", .004)
        dfill(h, ellpts(ex, ez - .03, .13, .19), "#5B3A9A", .008)
        dfill(h, ellpts(ex, ez - .1, .1, .09), "#A98BDB", .012)
        dfill(h, ellpts(ex, ez - .01, .06, .09), "#22163A", .016)
        dfill(h, ellpts(ex - s * .05, ez + .06, .045, .055), "#FFFFFF", .02)
        dfill(h, ellpts(ex + s * .05, ez - .12, .02, .02), "#FFFFFF", .02)
        lash = [(ex - s * .19, ez + .08), (ex - s * .08, ez + .19), (ex + s * .08, ez + .21), (ex + s * .2, ez + .15)]
        dline(h, [(ex + s * .16, ez + .17), (ex + s * .27, ez + .23)], .04, DK, .022, taper=(1, .8, .3))
        dline(h, lash, .06, DK, .022, taper=(.4, 1, .5))
        dline(h, [(ex - s * .12, ez + .38), (ex + s * .02, ez + .42), (ex + s * .15, ez + .4)], .025, DK, .006, taper=(.3, 1, .3))
        dfill(h, ellpts(s * .6, -.32, .11, .05), "#F6C1CB", .003)
    dfill(h, ellpts(0, -.45, .06, .04, part=.5, start=math.pi, n=16) + [(.06, -.45)], "#8E3B4A", .006)
    return shoot("zack", 1.72, VIEWS, face_c=(0, 0, 1.4), face_h=.72)


for name in WHICH:
    files = {"hypo": build_hypo, "miko": build_miko, "zack": build_zack}[name]()
    print("ГОТОВО", name, files)
