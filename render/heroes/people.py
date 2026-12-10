# 5 героев в стиле «красное худи»: CHAR=<boy|teen|woman|man|granny> blender -b --factory-startup --python people.py -- <папка>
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


def T(c):   # (свет, тень, рим) -> тун
    return toon(c[0], c[1], .26, rough=.0, rim=c[2] if len(c) > 2 else None, rimw=.8)


CHARS = {
    "boy": dict(S=.7, LS=.8, HS=1.2, top="hoodie", c=("#3B7BD4", "#24509A", "#7FAEEE"), hem=("#2F66B8", "#1E4282"), line="#1A3C78",
                legs=("#2B3550", "#1D2438"), lamp="#4A5878", shoe=("#F2F2F5", "#B8BCC8"), heel="#F2C230",
                hat="cap", hatc=("#F2C230", "#B8861C", "#FFE07A"), cap_back=True, hair=None,
                eyes="sly", mouth="open", glasses=None, ear=None, belly=0, stoop=0, skirt=None, lash=False),
    "teen": dict(S=.86, HS=1.06, top="hoodie", c=("#8450C8", "#58308E", "#B48AEE"), hem=("#6E40AE", "#4A2878"), line="#3E2070",
                 legs=("#1E1D2B", "#17161F"), lamp="#4A4A62", shoe=("#F2F2F5", "#B8BCC8"), heel="#8450C8",
                 hat=None, hair=("#E8782C", "#A84A18", "#FFA860"), hairdo="tail", bang=.05, lip="#E88A9A",
                 eyes="sly", mouth="smirk", glasses=None, ear="stud", earc="#F2F2F5", belly=0, stoop=0, skirt=None, lash=True),
    "woman": dict(S=.93, HS=1.0, top="sweater", c=("#3E9E62", "#256A40", "#7ED29A"), hem=("#34885A", "#1F5C38"), line="#1C5032",
                  legs=("#2A3044", "#1C2030"), lamp=None, shoe=("#F2F2F5", "#B8BCC8"), heel="#3E9E62",
                  hat=None, hair=("#F2CC66", "#B88A2C", "#FFE8A0"), hairdo="bun", lip="#E07A8C", stripe="#F2EEDC",
                  eyes="sly", mouth="smirk", glasses=None, ear="hoop", earc="#F0BE3A", belly=0, stoop=0, skirt=None, lash=True),
    "man": dict(S=1.03, HS=1.0, top="polo", c=("#EC8A32", "#B0561A", "#FFB878"), hem=("#D87A28", "#9C4C16"), line="#8A3E10",
                legs=("#33405E", "#232C44"), lamp=None, shoe=("#5A4636", "#3A2C22"), heel="#5A4636",
                hat="cap", hatc=("#2E4C8E", "#1E3264", "#5A7CC0"), cap_back=False, hair=None,
                eyes="sly", mouth="smirk", glasses=("#D8DEEA", "rect"), stache="#7A5236", ear=None, belly=.05, stoop=0, skirt=None, lash=False),
    "granny": dict(S=.86, HS=1.02, top="cardigan", c=("#A585D4", "#70549E", "#CDB4F2"), hem=("#9274C2", "#62488C"), line="#4E3678",
                   legs=("#3A3A52", "#2A2A3C"), lamp=None, shoe=("#4A3428", "#2E2018"), heel="#4A3428",
                   hat=None, hair=("#DCDCE6", "#9A9AAE", "#FFFFFF"), hairdo="bun",
                   eyes="happy", mouth="smirk", glasses=("#E8C050", "round"), ear="stud", earc="#F2F2F5", belly=.02, stoop=9,
                   skirt=("#4A4A70", "#32324E"), lash=True),
}
CH = CHARS[os.environ.get("CHAR", "boy")]


def wsquash(objs, ZS, KZ, KX):
    """Сжатие худи в МИРОВЫХ координатах (раньше в локальных - и наконечники уезжали к шее)."""
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world
        inv = mw.inverted()
        for v in o.data.vertices:
            p = mw @ v.co
            if p.z < ZS:
                p.z = ZS - (ZS - p.z) * KZ
            p.x *= KX
            v.co = inv @ p


def sqz(z, ZS=1.25, KZ=.74):
    return z if z >= ZS else ZS - (ZS - z) * KZ


exec(open(os.path.join(os.path.dirname(LIB), "cloth.py"), encoding="utf-8").read())


exec(open(os.path.join(os.path.dirname(LIB), "rig.py"), encoding="utf-8").read())


def build():
    new_scene("#8FC3EC", "#6DBB55", "#4E9440", sun=SUN, sun_e=3.4)
    soft_scene()
    arms_i, legs_i = [], []
    sc = bpy.context.scene
    for k, v in (("shadow_resolution_scale", 1.0), ("taa_render_samples", 48)):
        try:
            setattr(sc.eevee, k, v)
        except Exception:
            pass
    top = T(CH["c"])
    blk = toon(C["BLK"], C["BLKs"], .4, rough=.02, nscale=6, streak=4)
    pants = toon(CH["legs"][0], CH["legs"][1], .4, rough=.02, nscale=6, streak=4)
    face = toon(C["BLK"], C["BLKs"], .22, rough=.0)
    glv = toon(C["GLV"], C["GLVs"], .3, rough=.0, rim="#4A4860", rimw=.82)
    wht = toon(C["WHITE"], C["WHITEs"], .4)
    shoem = toon(*CH["shoe"], .4)
    parts, lines, small = [], [], []
    before = set(bpy.data.objects)
    # ---- ноги
    for s in (-1, 1):
        kn, an, yaw, pitch = POSE["legs"][s]
        a = (s * .105, 0, .84)
        b = (an[0], an[1], an[2] if an[2] is not None else FZ + .09)
        ch_ = chain([a, kn, b], [.068, .064, .061], pants)
        parts += ch_
        legs_i.append((s, ch_[0], ch_[1], a, kn, b))
        if CH["lamp"]:
            for p0, p1 in ((a, kn), (kn, b)):
                lines.append(limb((p0[0] + s * .061, p0[1] - .031, p0[2] - (.14 if p0 is a else 0)), (p1[0] + s * .058, p1[1] - .03, p1[2] + (.05 if p1 is b else 0)),
                                  .005, flat(CH["lamp"]), caps=False, seg=6))
        th = math.radians(s * 7)
        rot = lambda x, y: (x * math.cos(th) - y * math.sin(th), x * math.sin(th) + y * math.cos(th))
        c0 = Vector((s * .11, -.005, 0))
        shoe = ell((c0.x, c0.y, FZ + .056), (.08, .135, .042), shoem)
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
        heel = box((c0.x + hx, c0.y + hy, FZ + .055), (.018, .01, .028), toon(CH["heel"], CH["heel"], .4))
        sx, sy = rot(s * .074, -.06)
        side = box((c0.x + sx + s * .006, c0.y + sy, FZ + .05), (.01, .045, .016), toon(CH["heel"], CH["heel"], .4))
        for o in (shoe, sole, heel, side):
            o.rotation_euler.z = th
        parts += [shoe, sole]
        small += [shoe, sole]
        lines += [heel, side]
        B0 = Vector((s * .108, -.005, FZ + .09))
        Rm = (Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(pitch), 3, "X"))
        xform([shoe, sole, heel, side], Matrix.Translation(Vector(b) - B0) @ about(B0, Rm))
    if CH["skirt"]:   # длинная юбка-колокол до середины голени
        sk = lathe([(.1, .25), (.115, .275), (.3, .27), (.55, .255), (.8, .24), (.9, .235)], .78,
                   toon(CH["skirt"][0], CH["skirt"][1], .3, rim="#7070A0", rimw=.8), xs=1.0, seg=64)
        parts.append(sk)
        lines.append(ring_line(sk, .13, .0055, "#26263C", rad=.6, n=64))
        for x in (-.12, .05, .16):
            lines.append(on_surface(sk, dense((x, 0, .7), (x * 1.15, 0, .2), 6, .002), .0045, "#2E2E48"))
    leg_objs = set(bpy.data.objects) - before
    # ---- верх-«бутыль» (пропорции как у героя в красном худи)
    bl = CH["belly"]
    prof = [(.74, .18), (.755, .23), (.79, .262), (.85, .268), (.95, .258), (1.08, .242), (1.2, .235),
            (1.3, .232), (1.38, .218), (1.43, .175), (1.46, .1)]
    prof = [(z, r + bl * math.exp(-((z - .98) / .16) ** 2)) for z, r in prof]
    body = lathe(prof, .74 + bl, top, xs=.95, seg=64)
    parts.append(body)
    hem = lathe([(.715, .2), (.73, .245), (.8, .267 + bl * .3), (.815, .258 + bl * .3)], .75 + bl, T(CH["hem"] + (CH["c"][2],)), xs=.96, seg=64)
    parts.append(hem)
    for s in (-1, 1):
        el, wr, fist = POSE["arms"][s]
        sh, el, wr = Vector((s * .26, 0, 1.355)), Vector(el), Vector(wr)
        parts.append(ell(sh, (.075, .072, .075), top))
        up_ = limb(sh, el, .073, top, .07)
        parts.append(up_)
        parts.append(ell(el, (.07, .07, .07), top))
        lo_ = limb(el, wr, .07, top, .066)
        parts.append(lo_)
        arms_i.append((s, up_, lo_, sh, el, wr))
        W0 = Vector((s * .315, -.03, .82))
        n0 = len(lines)
        hp = hand(s, glv, lines, W0, fist)
        q = Vector((0, 0, -1)).rotation_difference((wr - el).normalized())
        M = Matrix.Translation(wr) @ q.to_matrix().to_4x4() @ Matrix.Translation(-W0)
        xform(hp + lines[n0:], M)
        parts += hp
        small += hp
    t0 = len(lines)
    LW = .0055
    kind = CH["top"]
    if kind == "hoodie":
        bpy.ops.mesh.primitive_torus_add(major_radius=.125, minor_radius=.036, major_segments=48, minor_segments=14,
                                         location=(0, .035, 1.43), rotation=(math.radians(18), 0, 0))
        hood = act()
        finish(hood, top)
        parts.append(hood)
        back = ell((0, .15, 1.34), (.15, .05, .14), top)
        bm = bmesh.new()
        bm.from_mesh(back.data)
        for v in bm.verts:
            if v.co.z < 0:
                v.co.x *= 1 + v.co.z * 2.2
        bm.to_mesh(back.data)
        bm.free()
        parts.append(back)
        small.append(back)
        for s in (-1, 1):
            lines.append(on_surface(body, curve3((s * .12, 0, 1.44), (s * .07, 0, 1.36), (s * .015, 0, 1.29), 10), LW, CH["line"]))
        for a, b in (((-.1, 0, .99), (.1, 0, .99)), ((-.1, 0, .99), (-.15, 0, .86)), ((.1, 0, .99), (.15, 0, .86))):
            lines.append(on_surface(body, dense(a, b, 10, .002), LW, CH["line"]))
        lines.append(on_surface(body, curve3((-.155, 0, .86), (0, 0, .835), (.155, 0, .86), 14), LW, CH["line"]))
        for s in (-1, 1):   # шнурки
            x = s * .045
            lines.append(strand([(x, -.172, 1.38), (x * 1.25, -.182, 1.27), (x * 1.4, -.18, 1.17)], .0095, .0095, wht, res=6))
            lines.append(limb((x * 1.4, -.18, 1.17), (x * 1.42, -.18, 1.14), .0115, toon("#C8C8D0", "#A6A6B2", .4), seg=8))
    elif kind == "sweater":   # круглый ворот-резинка + полоски
        for z, w in ((1.17, .014), (1.115, .014)):
            lines.append(ring_line(body, z, w, CH["stripe"], rad=.6, n=64))
        bpy.ops.mesh.primitive_torus_add(major_radius=.088, minor_radius=.03, major_segments=40, minor_segments=12, location=(0, .0, 1.425))
        col = act()
        finish(col, T(CH["hem"]))
        parts.append(col)
        small.append(col)
        for s in (-1, 1):
            lines.append(on_surface(body, curve3((s * .17, 0, 1.36), (s * .12, 0, 1.27), (s * .09, 0, 1.2), 8, .002), LW, CH["line"]))
            lines.append(on_surface(body, curve3((s * .2, 0, 1.0), (s * .175, 0, .96), (s * .165, 0, .91), 6, .002), LW * .9, CH["line"]))
    elif kind == "polo":   # воротник + планка с пуговицами
        for s in (-1, 1):
            for p in surf_pts(body, [(s * .085, 0, 1.385)], lift=.004):
                fl = ell(p, (.085, .014, .05), T(CH["hem"]), 32, 12)
                fl.rotation_euler = (math.radians(-12), 0, math.radians(s * 28))
                fl.rotation_euler.y = math.radians(s * -38)
                parts.append(fl)
                small.append(fl)
        for x in (-.022, .022):
            lines.append(on_surface(body, dense((x, 0, 1.38), (x, 0, 1.24), 6), LW, CH["line"]))
        lines.append(on_surface(body, dense((-.022, 0, 1.24), (.022, 0, 1.24), 4), LW, CH["line"]))
        for z in (1.35, 1.29):
            for p in surf_pts(body, [(0, 0, z)], lift=.006):
                lines.append(ell(p, (.011, .007, .011), wht, 16, 8))
        for s in (-1, 1):
            lines.append(on_surface(body, curve3((s * .2, 0, 1.0), (s * .175, 0, .96), (s * .165, 0, .91), 6, .002), LW * .9, CH["line"]))
    elif kind == "cardigan":   # V-вырез, планка, пуговицы, карманы
        for s in (-1, 1):
            lines.append(on_surface(body, curve3((s * .1, 0, 1.44), (s * .05, 0, 1.3), (s * .006, 0, 1.17), 10), LW * 1.1, CH["line"]))
        lines.append(on_surface(body, dense((0, 0, 1.17), (0, 0, .74), 12), LW, CH["line"]))
        for z in (1.12, 1.0, .88, .78):
            for p in surf_pts(body, [(-.012, 0, z)], lift=.008):
                lines.append(ell(p, (.016, .01, .016), toon("#F0E6D2", "#BCAE98", .4), 16, 8))
        for s in (-1, 1):
            x0, x1 = s * .07, s * .17
            lines.append(on_surface(body, dense((x0, 0, .92), (x1, 0, .92), 6), LW, CH["line"]))
            lines.append(on_surface(body, dense((x0, 0, .92), (x0, 0, .8), 6), LW, CH["line"]))
            lines.append(on_surface(body, dense((x1, 0, .92), (x1, 0, .8), 6), LW, CH["line"]))
        sh = lathe([(1.4, .1), (1.435, .095), (1.46, .07)], .74, toon("#F2EEE4", "#C4BCAA", .35), seg=40)   # блузка в вырезе
        parts.append(sh)
        small.append(sh)
    parts.append(limb((0, 0, 1.38), (0, 0, HC - .15), .058, blk))
    lines.append(ring_line(hem, .8, LW, CH["line"], rad=.6, n=64))
    C2 = dict(line=CH["line"], light=CH["c"][2], seam=CH["c"][2], cuffmat=T(CH["hem"] + (CH["c"][2],)),
              legline="#4C5070", leglight="#626888", legseam=None if CH["lamp"] else "#5A6488")
    KIND, HFOLD = kind, kind in ("sweater", "polo")
    lp_, LA_, LT_ = cloth_details(body, hem, arms_i, legs_i, C2, KIND, HFOLD)
    lines[t0:t0] = LA_
    t0 += len(LA_)
    lines += LT_
    parts += lp_
    small += lp_
    torso_lines = [o for o in lines[t0:] if o]
    # ---- голова
    before = set(bpy.data.objects)
    h = Head((0, 0, HC), (.235, .222, .215))
    parts.append(ell(h.c, h.r, face, 56, 28))
    hd = None
    if CH["hat"] == "cap":   # кепка
        cc = CH["hatc"]
        capm = T(cc)
        CZ = HC + .04
        dome = ell((0, 0, CZ), (.243, .235, .215), capm, 56, 28)
        bm = bmesh.new()
        bm.from_mesh(dome.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < .03], context="VERTS")
        bm.to_mesh(dome.data)
        bm.free()
        parts.append(dome)
        sy = 1 if CH["cap_back"] else -1
        brim = ell((0, sy * .27, CZ + .035), (.15, .14, .014), capm, 40, 12)
        brim.rotation_euler.x = math.radians(-sy * 10)
        parts.append(brim)
        small.append(brim)
        parts.append(ell((0, 0, CZ + .213), (.03, .03, .018), capm))
        hd_cap = Head((0, 0, CZ), (.243, .235, .215))
        hd = Head((0, 0, CZ), (.243, .235, .215))
        hc = cc[2]
    elif CH["hair"]:
        hm = T(CH["hair"])
        hair = ell((0, .005, HC + .005), (.247, .236, .228), hm, 160, 96)
        bm = bmesh.new()
        bm.from_mesh(hair.data)
        for v in bm.verts:
            fr = min(1.0, max(0.0, (1 - v.co.y / .236) / 2))  # 0 сзади, .5 сбоку, 1 спереди
            ang = math.atan2(v.co.x, -v.co.y)
            lim = -.17 + .29 * fr ** 1.5 + CH.get("bang", 0) * math.sin(ang * 2.2) * fr
            k = min(1.0, max(0.0, (v.co.z - lim) / .025 + .5))   # плавно уводим под кожу головы
            v.co *= .9 + .1 * k
        bm.to_mesh(hair.data)
        bm.free()
        parts.append(hair)
        if CH["hairdo"] == "bun":
            parts.append(ell((0, .1, HC + .215), (.095, .09, .085), hm))
        else:   # хвост
            parts.append(ell((0, .2, HC + .08), (.05, .045, .05), hm))
            tail = strand([(0, .22, HC + .08), (0, .3, HC + .02), (.02, .32, HC - .12), (.05, .29, HC - .26)], .065, .025, hm, res=12)
            parts.append(tail)
            lines.append(ell((0, .235, HC + .08), (.03, .03, .03), toon("#E0407A", "#A02858", .4)))
        hd = Head((0, .005, HC + .005), (.247, .236, .228))
        hc = CH["hair"][2]
    if CH["ear"] == "stud":
        for s in (-1, 1):
            parts.append(ell((s * .232, -.01, HC - .105), (.017, .017, .017), toon(CH["earc"], "#B8BCC8", .4)))
    elif CH["ear"] == "hoop":
        for s in (-1, 1):
            bpy.ops.mesh.primitive_torus_add(major_radius=.045, minor_radius=.0075, major_segments=32, minor_segments=8,
                                             location=(s * .236, -.01, HC - .145), rotation=(0, math.radians(90), 0))
            hp_ = act()
            finish(hp_, toon(CH["earc"], "#B0801C", .4))
            parts.append(hp_)
            small.append(hp_)
    head_objs = set(bpy.data.objects) - before
    wsquash([body, hem] + torso_lines, 1.25, 1.0, 1.08)   # длина худи как в одобренной версии
    for o in parts:
        bline(o, OLW * (.55 if o in small else 1.0))
    if CH["skirt"]:
        pass
    before = set(bpy.data.objects)
    if hd:   # блик-дуга на шапке/волосах
        arc = [(-.6 + .28 * t, .48 + .22 * math.sin(math.pi * .5 * t)) for t in [k / 10 for k in range(11)]]
        dline(hd, arc, .1, hc, .008, taper=(.15, 1, .15))
    if CH["hat"] == "cap" and CH["cap_back"]:   # кепка задом наперёд: окошко застёжки спереди
        dfill(hd_cap, ellpts(0, .16, .2, .13, n=24, part=.5, start=math.pi) + [(.2, .16)], C["BLK"], .006)
        dline(hd_cap, [(-.2, .16), (.2, .16)], .03, CH["hatc"][1], .008, taper=(1, 1, 1))
    if CH.get("stache"):
        st = [(x / 12 * .3 - .15, -.33 + .04 * math.cos(math.pi * (x / 12 - .5)) - .03 * abs(x / 12 - .5)) for x in range(13)]
        dfill(h, st + [(.15, -.38), (.05, -.36), (0, -.34), (-.05, -.36), (-.15, -.38)], CH["stache"], .009)
    ey = CH["eyes"]
    eye_objs = {}
    for s in (-1, 1):
        bE = set(bpy.data.objects)
        if ey == "sly":
            top_, bot = [], []
            for k in range(41):
                t = k / 40
                x = s * (.11 + .55 * t)
                q = math.sqrt(max(0, 1 - ((t - .5) * 2) ** 2))
                top_.append((x, .0 - .09 * (1 - t)))
                bot.append((x, -.02 - .09 * (1 - t) - .15 * q))
            dfill(h, top_ + list(reversed(bot)), C["EYE"], .008)
            if CH["lash"]:
                dline(h, [(s * .6, -.01), (s * .72, .05), (s * .8, .06)], .055, C["EYE"], .008, taper=(1, .8, .2))
                dline(h, [(s * .55, -.04), (s * .66, -.01), (s * .74, .0)], .045, C["EYE"], .008, taper=(1, .8, .2))
        elif ey == "round":
            dfill(h, ellpts(s * .3, -.05, .14, .19, n=36), C["EYE"], .008)
            dfill(h, ellpts(s * .32, -.07, .05, .07, n=20), C["BLK"], .012)
        elif ey == "happy":   # прищур-улыбка «^^»
            P = [(s * (.14 + .4 * k / 12), -.1 + .11 * math.sin(math.pi * k / 12)) for k in range(13)]
            dline(h, P, .085, C["EYE"], .008, taper=(.4, 1, .4))
            if CH["lash"]:
                dline(h, [(s * .54, -.09), (s * .62, -.06), (s * .66, -.05)], .04, C["EYE"], .008, taper=(1, .8, .2))
        eye_objs[s] = set(bpy.data.objects) - bE
    if CH["glasses"]:
        gc, gk = CH["glasses"]
        a_, b_ = (.21, .2) if gk == "round" else (.24, .15)
        for s in (-1, 1):
            ring = ellpts(s * .37, -.05, a_, b_, n=40)
            dline(h, ring + ring[:2], .045, gc, .06, taper=(1, 1, 1))
            dline(h, [(s * .6, -.0), (s * .8, .02)], .04, gc, .06, taper=(1, 1, 1))
        dline(h, [(-.16, -.02), (0, .01), (.16, -.02)], .04, gc, .06, taper=(1, 1, 1))
    bM = set(bpy.data.objects)
    if True:
        m = [(.0 + .14 * math.cos(math.pi * k / 16), -.42 - .1 * math.sin(math.pi * k / 16)) for k in range(17)]
        dfill(h, m + [(.14, -.41), (-.14, -.41)], "#E4E2DA", .008)
    mouth_open = set(bpy.data.objects) - bM
    bM = set(bpy.data.objects)
    if True:
        m = [(-.02 + .18 * k / 16, -.47 + .07 * k / 16 + .025 * math.sin(math.pi * k / 16)) for k in range(17)]
        m2 = [(x, z - .06 * math.sin(math.pi * (x + .02) / .18)) for x, z in reversed(m)]
        dfill(h, m + m2, CH.get("lip", "#DAD8CE"), .008)
    mouth_closed = set(bpy.data.objects) - bM
    for o in (mouth_closed if CH["mouth"] == "open" else mouth_open):
        o.hide_render = True
    head_objs |= set(bpy.data.objects) - before
    # голова: поворот позы + масштаб (у ребёнка голова крупнее)
    yw, pt, rl = POSE["head"]
    pt += CH["stoop"] * .6
    Rh = (Matrix.Rotation(math.radians(yw), 3, "Z") @ Matrix.Rotation(math.radians(pt), 3, "X")
          @ Matrix.Rotation(math.radians(rl), 3, "Y")) * CH["HS"]
    xform(list(head_objs), about((0, 0, HC - .19), Rh))
    allm = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE") and o.name != "Plane"]
    if CH["stoop"]:   # сутулость: всё выше пояса чуть вперёд
        xform([o for o in allm if o not in leg_objs], about((0, 0, .84), Matrix.Rotation(math.radians(CH["stoop"]), 3, "X")))
    LS = CH.get("LS", 1.0)
    if LS != 1.0:   # короче ноги, корпус опускаем
        xform(list(leg_objs), about((0, 0, FZ), Matrix.Diagonal((1, 1, LS))))
        xform([o for o in allm if o not in leg_objs], Matrix.Translation((0, 0, -(.84 - FZ) * (1 - LS))))
    S = CH["S"]
    xform(allm, about((0, 0, FZ), Matrix.Diagonal((S, S, S))))
    bpy.context.view_layer.update()
    for o in allm:
        o.location.z += DZ
        o.visible_shadow = False
        if "ol" in o.modifiers:   # контур одинаковой экранной толщины при любом масштабе
            o.modifiers["ol"].thickness /= o.matrix_world.to_scale()[0] ** .5
    for o in parts:   # мягкая тень героя на землю и на себя
        o.visible_shadow = True
    bpy.data.objects["Plane"].location.z = FZ + DZ - .003   # земля прямо под подошвой
    Sd = Matrix.Diagonal((S, S, S))
    Mu = Matrix.Translation((0, 0, DZ)) @ about((0, 0, FZ), Sd) @ Matrix.Translation((0, 0, -(.84 - FZ) * (1 - LS))) \
        @ about((0, 0, .84), Matrix.Rotation(math.radians(CH["stoop"]), 3, "X"))
    Ml = Matrix.Translation((0, 0, DZ)) @ about((0, 0, FZ), Sd) @ about((0, 0, FZ), Matrix.Diagonal((1, 1, LS)))
    eye_c = {s: h.p(s * (.34 if ey != "round" else .3), -.07, 0) for s in (-1, 1)}
    rig_character(os.environ.get("CHAR", "boy"), Mu, Ml, about((0, 0, HC - .19), Rh), head_objs, eye_objs, eye_c, mouth_open, mouth_closed, S)
    H = 2.3 + DZ + FZ + .05
    sc.render.resolution_x, sc.render.resolution_y = 900, 1125
    cd = bpy.data.cameras.new("cam")
    cd.sensor_fit, cd.sensor_height, cd.lens = "VERTICAL", 24, 55
    cam = bpy.data.objects.new("cam", cd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    vf = 2 * math.atan(12 / cd.lens)
    files = []
    name0 = os.environ.get("CHAR", "boy")
    for name, ang, el in ([] if os.environ.get("NO_RENDER") else (("front", 0, 4), ("q", -35, 8))):
        tz, hh = H * .5, H * 1.18
        tgt = Vector((0, 0, tz))
        dist = (hh / 2) / math.tan(vf / 2)
        a, e = math.radians(ang), math.radians(el)
        cam.location = tgt + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = (tgt - cam.location).to_track_quat("-Z", "Y")
        f = os.path.join(OUT, f"{name0}-{name}.png")
        sc.render.filepath = f
        bpy.ops.render.render(write_still=True)
        files.append(f)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{name0}.blend"))
    return files


print("ГОТОВО", build())
