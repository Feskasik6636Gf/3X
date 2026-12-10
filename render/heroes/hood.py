# Герой «красное худи»: blender -b --factory-startup --python hood.py -- <папка> [front,q,face,back]
import os, sys, math, random
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "heroes.py")
src = open(LIB, encoding="utf-8").read().split("# ================= 1.")[0]
_i = sys.argv.index("--")
sys.argv = sys.argv[:_i + 1] + [sys.argv[_i + 1], "none", sys.argv[_i + 2] if len(sys.argv) > _i + 2 else "front,q,face,back"]
exec(src)
AMB = .15
from mathutils import Vector, noise
import bmesh

random.seed(7)
C = dict(RED="#C8302E", REDs="#8C1E22", RIM="#E06A60", REDh="#D9524E", LINE="#7E1A1E", CUFF="#8A1C22",
         STROKE="#E8706A", BLK="#1E1D2B", BLKs="#17161F", GLV="#282636", GLVs="#16141E", OL="#14141C", EYE="#F0E6C0", MOUTH="#ECECEF",
         KNUCK="#55536A", LAMP="#4A4A62", WHITE="#F2F2F5", WHITEs="#B8BCC8", SOLE="#C8C8D0", HEEL="#C8302E")
OLW = .03
SUN = (52, 0, -38)
DZ = .46           # всё поднимаем на столько в конце (ноги длиннее)
FZ = -.28          # уровень ступней до подъёма
HC = 1.70          # центр головы


def sun_dir():
    rx, rz = math.radians(SUN[0]), math.radians(SUN[2])
    d = Vector((0, math.sin(rx), -math.cos(rx)))
    return Vector((d.x * math.cos(rz) - d.y * math.sin(rz), d.x * math.sin(rz) + d.y * math.cos(rz), d.z))


def bline(o, w=OLW, col=None):
    """Рукотворный контур: плавная вариация толщины ±20%, чуть толще в тени."""
    col = col or C["OL"]
    Ld = -sun_dir()
    vg = o.vertex_groups.new(name="olw")
    mw = o.matrix_world
    for v in o.data.vertices:
        p = mw @ v.co
        n = (mw.to_3x3() @ v.normal).normalized()
        sh = max(0.0, -n.dot(Ld))
        wv = .76 + .22 * noise.noise(p * 3.5) + .12 * sh
        vg.add([v.index], max(.5, min(1.0, wv)), "REPLACE")
    outline(o, w * 1.1, col)
    md = o.modifiers["ol"]
    md.vertex_group = "olw"
    md.thickness_vertex_group = .5
    return o


def surf_pts(o, pts, view=(0, 1, 0), lift=.004):
    dv = Vector(view).normalized()
    inv = o.matrix_world.inverted()
    hits = []
    for p in pts:
        org = Vector(p) - dv * 3
        ok, loc, nor, _ = o.ray_cast(inv @ org, inv.to_3x3() @ dv)
        if ok:
            hits.append(o.matrix_world @ loc + (o.matrix_world.to_3x3() @ nor).normalized() * lift)
    return hits


def on_surface(o, pts, width, col, view=(0, 1, 0), lift=.004, mat=None, w1=.6):
    hits = surf_pts(o, pts, view, lift)
    if len(hits) >= 2:
        return strand(hits, width, width * w1, mat or flat(col), res=4)


def dense(a, b, n=8, jit=0.0):
    out = []
    for k in range(n + 1):
        p = [a[i] + (b[i] - a[i]) * k / n for i in range(3)]
        if jit and 0 < k < n:
            p[0] += random.uniform(-jit, jit)
            p[2] += random.uniform(-jit, jit)
        out.append(tuple(p))
    return out


def curve3(a, b, c, n=8, jit=.003):
    return dense(a, b, n // 2, jit)[:-1] + dense(b, c, n // 2, jit)


def ring_line(o, z, width, col, rad=1.0, n=48):
    pts = []
    inv = o.matrix_world.inverted()
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        d = Vector((-math.cos(a), -math.sin(a), 0))
        org = Vector((math.cos(a) * rad, math.sin(a) * rad, z))
        ok, loc, nor, _ = o.ray_cast(inv @ org, inv.to_3x3() @ d)
        if ok:
            pts.append(o.matrix_world @ loc + (o.matrix_world.to_3x3() @ nor).normalized() * .004)
    return strand(pts, width, width, flat(col), res=2)


def zig_ring(a, b, r, width, col, n=26, amp=.012):
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    u = ax.orthogonal().normalized()
    v = ax.cross(u)
    pts = []
    for k in range(n + 1):
        t = 2 * math.pi * k / n
        pts.append(b + (u * math.cos(t) + v * math.sin(t)) * r + ax * (amp if k % 2 else -amp * .3))
    return strand(pts, width, width, flat(col), res=2)


from mathutils import Matrix

POSES = {
    "stand": dict(arms={-1: ((-.29, -.005, 1.07), (-.315, -.04, .82), 0), 1: ((.29, -.005, 1.07), (.315, -.04, .82), 0)},
                  legs={-1: ((-.105, -.01, .43), (-.108, -.005, None), 0, 0), 1: ((.105, -.01, .43), (.108, -.005, None), 0, 0)},
                  head=(0, 0, 0), mouth="smirk",
                  shots=[("front", 0, 4, None, None), ("q", -35, 8, None, None)]),
    "up": dict(arms={-1: ((-.5, -.04, 1.47), (-.47, -.07, 1.82), 1), 1: ((.5, -.04, 1.47), (.47, -.07, 1.82), 1)},
               legs={-1: ((-.11, -.03, .43), (-.12, -.01, None), -8, 0), 1: ((.1, -.04, .44), (.13, .0, None), 10, 0)},
               head=(6, 10, -8), mouth="open",
               shots=[("up", 0, -4, 1.52, 1.78)]),
    "walk": dict(arms={-1: ((-.29, .03, 1.07), (-.31, .05, .83), 0), 1: ((.29, -.05, 1.07), (.31, -.11, .84), 0)},
                 legs={-1: ((-.08, -.12, .44), (-.05, -.16, None), -6, 0), 1: ((.11, .07, .42), (.12, .2, FZ + .16), 8, -28)},
                 head=(12, -6, 4), mouth="smirk",
                 shots=[("walk", -12, 6, None, None)]),
    "reach": dict(arms={-1: ((-.36, -.02, 1.64), (-.32, -.05, 1.98), 1), 1: ((.3, 0, 1.07), (.33, -.05, .83), 0)},
                  legs={-1: ((-.105, -.01, .43), (-.108, -.005, None), 0, 0), 1: ((.105, -.01, .43), (.108, -.005, None), 0, 0)},
                  head=(-14, 4, 6), mouth="smirk",
                  shots=[("reach", 18, 2, 1.35, 1.75)]),
    "over": dict(arms={-1: ((-.29, .01, 1.07), (-.315, -.03, .82), 0), 1: ((.29, .01, 1.07), (.315, -.03, .82), 0)},
                 legs={-1: ((-.105, -.01, .43), (-.108, -.005, None), 0, 0), 1: ((.105, -.01, .43), (.108, -.005, None), 0, 0)},
                 head=(-95, -4, 0), mouth="smirk",
                 shots=[("over", -145, 6, 1.5, .95)]),
}
POSE = POSES[os.environ.get("POSE", "stand")]


def xform(objs, M):
    bpy.context.view_layer.update()
    for o in objs:
        if o:
            o.matrix_world = M @ o.matrix_world


def about(p, R3):
    p = Vector(p)
    return Matrix.Translation(p) @ R3.to_4x4() @ Matrix.Translation(-p)


def hand(s, blk, lines, wr, fist=0):
    """Обычная перчатка: небольшая ладонь, 4 полусогнутых пальца, большой палец, серые линии."""
    out = []
    cx, cy, cz = wr.x + s * .006, wr.y - .01, wr.z - .075
    palm = ell((cx, cy, cz), (.054, .036, .066), blk)
    out.append(palm)
    out.append(limb((wr.x, wr.y, wr.z + .01), (cx, cy, cz + .03), .046, blk, .048))   # запястье
    for j in range(4):
        x0 = cx + s * (-.033 + .022 * j)
        L = .065 - .009 * abs(j - 1.5)
        if fist:   # кулак: пальцы подогнуты к ладони
            out.append(strand([(x0, cy, cz - .04), (x0, cy - .03, cz - .075), (x0, cy - .045, cz - .045),
                               (x0, cy - .04, cz - .015)], .017, .015, blk, res=8))
        else:
            out.append(strand([(x0, cy, cz - .04), (x0 + s * .002, cy - .012, cz - .04 - L * .6),
                               (x0 + s * .003, cy + .01, cz - .04 - L)], .015, .013, blk, res=8))
    out.append(strand([(cx - s * .043, cy - .014, cz + .018), (cx - s * .07, cy - .035, cz - .018),
                       (cx - s * .076, cy - .032, cz - .054)], .017, .014, blk, res=8))
    for k in range(3):   # продольные линии к костяшкам
        x = cx + s * (-.024 + .024 * k)
        lines.append(on_surface(palm, dense((x, 0, cz + .03), (x + s * .002, 0, cz - .025), 4), .0028, C["KNUCK"]))
    return out


exec(open(os.path.join(os.path.dirname(LIB), "cloth.py"), encoding="utf-8").read())


exec(open(os.path.join(os.path.dirname(LIB), "rig.py"), encoding="utf-8").read())


def build(face_scale=.27):
    new_scene("#8FC3EC", "#6DBB55", "#4E9440", sun=SUN, sun_e=3.4)
    soft_scene()
    arms_i, legs_i = [], []
    sc = bpy.context.scene
    for k, v in (("shadow_resolution_scale", 1.0), ("taa_render_samples", 48)):
        try:
            setattr(sc.eevee, k, v)
        except Exception:
            pass
    red = toon(C["RED"], C["REDs"], .24, rough=.0, rim=C["RIM"], rimw=.8)
    blk = toon(C["BLK"], C["BLKs"], .4, rough=.02, nscale=6, streak=4)
    face = toon(C["BLK"], C["BLKs"], .22, rough=.0)
    glv = toon(C["GLV"], C["GLVs"], .3, rough=.0, rim="#4A4860", rimw=.82)
    wht = toon(C["WHITE"], C["WHITEs"], .4)
    cuffm = toon("#A82A28", "#7A1C20", .24)
    parts, lines = [], []
    small = []
    # ---- ноги: длиннее и толще, почти вплотную, лампас
    for s in (-1, 1):
        kn, an, yaw, pitch = POSE["legs"][s]
        a = (s * .105, 0, .84)
        b = (an[0], an[1], an[2] if an[2] is not None else FZ + .09)
        ch_ = chain([a, kn, b], [.068, .064, .061], blk)
        parts += ch_
        legs_i.append((s, ch_[0], ch_[1], a, kn, b))
        for p0, p1 in ((a, kn), (kn, b)):
            lines.append(limb((p0[0] + s * .061, p0[1] - .031, p0[2] - (.14 if p0 is a else 0)), (p1[0] + s * .058, p1[1] - .03, p1[2] + (.05 if p1 is b else 0)),
                              .005, flat("#4A4A66"), caps=False, seg=6))
        n0, p0n = len(lines), len(parts)
        th = math.radians(s * 7)
        rot = lambda x, y: (x * math.cos(th) - y * math.sin(th), x * math.sin(th) + y * math.cos(th))
        c0 = Vector((s * .11, -.005, 0))
        shoe = ell((c0.x, c0.y, FZ + .056), (.08, .135, .042), wht)
        bm = bmesh.new()
        bm.from_mesh(shoe.data)
        for v in bm.verts:
            v.co.y -= .035
            v.co.z = max(v.co.z, -.02)
        bm.to_mesh(shoe.data)
        bm.free()
        sole = ell((c0.x, c0.y, FZ + .02), (.085, .142, .022), toon("#C9C9D0", "#A3A3AE", .3))
        bm = bmesh.new()
        bm.from_mesh(sole.data)
        for v in bm.verts:
            v.co.y -= .035
        bm.to_mesh(sole.data)
        bm.free()
        hx, hy = rot(0, .1)
        heel = box((c0.x + hx, c0.y + hy, FZ + .055), (.018, .01, .028), toon(C["HEEL"], "#A82C2C", .4))
        sx, sy = rot(s * .074, -.06)
        side = box((c0.x + sx + s * .006, c0.y + sy, FZ + .05), (.01, .045, .016), toon("#D0302C", "#A82C2C", .4))
        for o in (shoe, sole, heel, side):
            o.rotation_euler.z = th
        parts += [shoe, sole]
        small += [shoe, sole]
        lines += [heel, side]
        B0 = Vector((s * .108, -.005, FZ + .09))
        Rm = (Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(pitch), 3, "X"))
        xform([shoe, sole, heel, side], Matrix.Translation(Vector(b) - B0) @ about(B0, Rm))
    # ---- худи-«бутыль»
    body = lathe([(.74, .18), (.755, .23), (.79, .262), (.85, .268), (.95, .258), (1.08, .242), (1.2, .235),
                  (1.3, .232), (1.38, .218), (1.43, .175), (1.46, .1)], .74, red, xs=.95, seg=64)
    parts.append(body)
    hem = lathe([(.715, .2), (.73, .245), (.8, .267), (.815, .258)], .75, toon("#A62428", "#7A1A20", .33, rim=C["RIM"], rimw=.8), xs=.96, seg=64)
    parts.append(hem)
    sleeves = []
    for s in (-1, 1):
        el, wr, fist = POSE["arms"][s]
        sh, el, wr = Vector((s * .26, 0, 1.355)), Vector(el), Vector(wr)
        parts.append(ell(sh, (.075, .072, .075), red))                       # плечо скруглено
        sl = limb(sh, el, .073, red, .07)
        parts.append(sl)
        sleeves.append(sl)
        parts.append(ell(el, (.07, .07, .07), red))
        lo_ = limb(el, wr, .07, red, .066)
        parts.append(lo_)
        arms_i.append((s, sl, lo_, sh, el, wr))
        W0 = Vector((s * .315, -.03, .82))
        n0 = len(lines)
        hp = hand(s, glv, lines, W0, fist)
        q = Vector((0, 0, -1)).rotation_difference((wr - el).normalized())
        M = Matrix.Translation(wr) @ q.to_matrix().to_4x4() @ Matrix.Translation(-W0)
        xform(hp + lines[n0:], M)
        parts += hp
        small += hp
    t0 = len(lines)
    # капюшон: плоский горб на спине + V-кромка
    bpy.ops.mesh.primitive_torus_add(major_radius=.125, minor_radius=.036, major_segments=48, minor_segments=14,
                                     location=(0, .035, 1.43), rotation=(math.radians(18), 0, 0))
    hood = act()
    finish(hood, red)
    parts.append(hood)
    back = ell((0, .15, 1.34), (.15, .05, .14), red)
    bm = bmesh.new()
    bm.from_mesh(back.data)
    for v in bm.verts:   # капля: шире сверху, уже внизу
        if v.co.z < 0:
            v.co.x *= 1 + v.co.z * 2.2
    bm.to_mesh(back.data)
    bm.free()
    parts.append(back)
    small.append(back)
    for s in (-1, 1):
        lines.append(on_surface(body, curve3((s * .12, 0, 1.44), (s * .07, 0, 1.36), (s * .015, 0, 1.29), 10), .0055, C["LINE"]))
    parts.append(limb((0, 0, 1.38), (0, 0, HC - .15), .058, blk))
    # ---- голова и шапка шире
    before = set(bpy.data.objects)
    h = Head((0, 0, HC), (.235, .222, .215))
    parts.append(ell(h.c, h.r, face, 56, 28))
    DC = HC + .1
    dome = ell((0, 0, DC), (.243, .235, .21), toon("#B82D2C", "#7A1A2C", .3, rough=.0, rim=C["RIM"], rimw=.8), 56, 28)
    bm = bmesh.new()
    bm.from_mesh(dome.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < .02], context="VERTS")
    bm.to_mesh(dome.data)
    bm.free()
    parts.append(dome)
    cb = HC + .02
    parts.append(lathe([(cb - .006, .243), (cb - .002, .254), (cb + .012, .261), (cb + .05, .265), (cb + .09, .262), (cb + .102, .254), (cb + .107, .245)],
                       .97, toon("#8A2428", "#7A1C2C", .42, rough=.0), seg=56))
    parts.append(ell((0, 0, DC + .225), (.045, .045, .042), toon("#B82D2C", "#7A1A2C", .3)))
    for s in (-1, 1):
        parts.append(ell((s * .232, -.01, HC - .06), (.021, .021, .021), wht))
        parts.append(limb((s * .233, -.01, HC - .096), (s * .233, -.01, HC - .122), .008, wht))
    head_objs = set(bpy.data.objects) - before
    # ---- нарисованные линии: карман, швы реглана, складки, локти
    LW = .0055
    for a, b in (((-.1, 0, .99), (.1, 0, .99)), ((-.1, 0, .99), (-.15, 0, .86)), ((.1, 0, .99), (.15, 0, .86))):
        lines.append(on_surface(body, dense(a, b, 10, .002), LW, C["LINE"]))
    lines.append(on_surface(body, curve3((-.155, 0, .86), (0, 0, .835), (.155, 0, .86), 14), LW, C["LINE"]))
    for s in (-1, 1):
        sl = sleeves[(s + 1) // 2]
        lines.append(on_surface(body, curve3((s * .215, 0, 1.3), (s * .2, 0, 1.18), (s * .21, 0, 1.06), 10, jit=.0), LW, C["LINE"]))
    lines.append(ring_line(hem, .8, LW, C["LINE"], rad=.6, n=64))
    for s in (-1, 1):
        lines.append(on_surface(body, curve3((s * .17, 0, 1.36), (s * .12, 0, 1.27), (s * .09, 0, 1.2), 8, .002), LW, "#8A1E24"))
        lines.append(on_surface(body, curve3((s * .2, 0, 1.0), (s * .175, 0, .96), (s * .165, 0, .91), 6, .002), LW * .9, "#8A1E24"))
        lines.append(on_surface(body, curve3((s * .23, 0, .84), (s * .2, 0, .82), (s * .19, 0, .79), 6, .002), LW * .7, "#8E1B1E"))
    for s in (-1, 1):   # шнурки
        x = s * .045
        lines.append(strand([(x, -.172, 1.38), (x * 1.25, -.182, 1.27), (x * 1.4, -.18, 1.17)], .0095, .0095, wht, res=6))
        lines.append(limb((x * 1.4, -.18, 1.17), (x * 1.42, -.18, 1.14), .0115, toon("#C8C8D0", "#A6A6B2", .4), seg=8))
    C2 = dict(line=C["LINE"], light=C["RIM"], seam=C["RIM"], cuffmat=toon("#A62428", "#7A1A20", .33, rim=C["RIM"], rimw=.8),
              legline="#4A4A66", leglight="#5E5E7C", legseam=None)
    KIND, HFOLD = "hoodie", True
    lp_, LA_, LT_ = cloth_details(body, hem, arms_i, legs_i, C2, KIND, HFOLD)
    lines[t0:t0] = LA_
    t0 += len(LA_)
    lines += LT_
    parts += lp_
    small += lp_
    before = set(bpy.data.objects)
    torso_lines = [o for o in lines[t0:] if o]
    pts = [(.253 * math.cos(2 * math.pi * k / 72), .253 * .97 * math.sin(2 * math.pi * k / 72), cb + .107) for k in range(73)]
    lines.append(strand(pts, OLW * .33, OLW * .33, flat(C["OL"]), res=2))
    a = -80.0
    while a < 80:
        r = math.radians(a)
        x, y = .2635 * math.sin(r), -.2635 * .97 * math.cos(r)
        ln = .075 * random.uniform(.4, .9)
        z0 = cb + .018 + random.uniform(0, .075 - ln)
        tl = math.tan(math.radians(random.uniform(-5, 5))) * ln
        lines.append(limb((x, y, z0), (x + tl * math.cos(r), y + tl * math.sin(r), z0 + ln), .0028, flat("#5E1218"), caps=False, seg=6))
        a += random.uniform(9, 16)
    head_objs |= set(bpy.data.objects) - before
    # худи короче и шире: всё ниже ZS сжимаем по высоте, корпус шире
    ZS, KZ, KX = 1.25, 1.0, 1.08
    bpy.context.view_layer.update()
    for o in [body, hem] + torso_lines:   # в мировых координатах
        mw = o.matrix_world
        inv = mw.inverted()
        for v in o.data.vertices:
            p = mw @ v.co
            if p.z < ZS:
                p.z = ZS - (ZS - p.z) * KZ
            p.x *= KX
            v.co = inv @ p
    for o in parts:
        bline(o, OLW * (.55 if o in small else 1.0))
    before = set(bpy.data.objects)
    hd = Head((0, 0, DC), (.243, .235, .21))
    arc = [(-.6 + .28 * t, .48 + .22 * math.sin(math.pi * .5 * t)) for t in [k / 10 for k in range(11)]]
    dline(hd, arc, .1, "#E05A5A", .008, taper=(.15, 1, .15))
    eye_objs = {}
    for s in (-1, 1):
        bE = set(bpy.data.objects)
        top, bot = [], []
        for k in range(41):
            t = k / 40
            x = s * (.11 + .55 * t)
            q = math.sqrt(max(0, 1 - ((t - .5) * 2) ** 2))
            top.append((x, .0 - .09 * (1 - t)))
            bot.append((x, -.02 - .09 * (1 - t) - .15 * q))
        dfill(h, top + list(reversed(bot)), C["EYE"], .008)
        eye_objs[s] = set(bpy.data.objects) - bE
    bM = set(bpy.data.objects)
    if True:   # открытая улыбка
        m = [(.08 + .1 * math.cos(math.pi * k / 16), -.42 - .08 * math.sin(math.pi * k / 16)) for k in range(17)]
        dfill(h, m + [(.18, -.41), (-.02, -.41)], "#E4E2DA", .008)
    mouth_open = set(bpy.data.objects) - bM
    bM = set(bpy.data.objects)
    if True:
        m = [(-.02 + .18 * k / 16, -.47 + .07 * k / 16 + .025 * math.sin(math.pi * k / 16)) for k in range(17)]
        m2 = [(x, z - .06 * math.sin(math.pi * (x + .02) / .18)) for x, z in reversed(m)]
        dfill(h, m + m2, "#DAD8CE", .008)
    mouth_closed = set(bpy.data.objects) - bM
    for o in (mouth_closed if POSE["mouth"] == "open" else mouth_open):
        o.hide_render = True
    head_objs |= set(bpy.data.objects) - before
    yw, pt, rl = POSE["head"]
    Rh = (Matrix.Rotation(math.radians(yw), 3, "Z") @ Matrix.Rotation(math.radians(pt), 3, "X")
          @ Matrix.Rotation(math.radians(rl), 3, "Y"))
    xform(list(head_objs), about((0, 0, HC - .19), Rh))
    for o in bpy.data.objects:
        if o.type in ("MESH", "CURVE") and o.name != "Plane":
            o.location.z += DZ
            o.visible_shadow = False
    for o in parts:   # мягкая тень героя на землю и на себя
        o.visible_shadow = True
    bpy.data.objects["Plane"].location.z = FZ + DZ - .003   # земля прямо под подошвой
    Mz = Matrix.Translation((0, 0, DZ))
    eye_c = {s: h.p(s * .38, -.08, 0) for s in (-1, 1)}
    rig_character("hood", Mz, Mz, about((0, 0, HC - .19), Rh), head_objs, eye_objs, eye_c, mouth_open, mouth_closed, 1.0)
    H = 2.3 + DZ + FZ + .05
    sc.render.resolution_x, sc.render.resolution_y = 900, 1125
    cd = bpy.data.cameras.new("cam")
    cd.sensor_fit, cd.sensor_height, cd.lens = "VERTICAL", 24, 55
    cam = bpy.data.objects.new("cam", cd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    vf = 2 * math.atan(12 / cd.lens)
    base = {o.name: o.modifiers["ol"].thickness for o in bpy.data.objects if o.type == "MESH" and "ol" in o.modifiers}
    files = []
    for name, ang, el, tz, hh in ([] if os.environ.get("NO_RENDER") else POSE["shots"]):
        tz = H * .5 if tz is None else tz + DZ
        hh = H * 1.18 if hh is None else hh
        k = max(.27, min(1.0, hh / (H * 1.18)))   # контур как экранная толщина
        for o in bpy.data.objects:
            if o.name in base:
                o.modifiers["ol"].thickness = base[o.name] * k
        tgt = Vector((0, 0, tz))
        dist = (hh / 2) / math.tan(vf / 2)
        a, e = math.radians(ang), math.radians(el)
        cam.location = tgt + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = (tgt - cam.location).to_track_quat("-Z", "Y")
        f = os.path.join(OUT, f"pose-{name}.png")
        sc.render.filepath = f
        bpy.ops.render.render(write_still=True)
        files.append(f)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"pose-{os.environ.get('POSE', 'stand')}.blend"))
    return files


print("ГОТОВО", build())
