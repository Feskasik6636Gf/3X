# Ткань: cel-шейдинг (3 тона, мягкая граница), мягкие тени, складки, швы, манжеты-резинки.
def _mixc(a, b, t):
    ca, cb = hexc(a), hexc(b)
    return tuple(ca[i] + (cb[i] - ca[i]) * t for i in range(3)) + (1,)


def toon(light, shade, thr=0.42, rough=0.0, rim=None, rimw=.7, nscale=22, streak=1.0, mid=True, sw=.025):
    """Cel: тень | полутон | свет, края слегка размыты (мягкая тень)."""
    key = ("cel", light, shade, thr, rim, rimw, mid, sw)
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new("cel_" + light)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    out, d, s, bw = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeBsdfDiffuse"), N.new("ShaderNodeShaderToRGB"), N.new("ShaderNodeRGBToBW")
    d.inputs["Color"].default_value = (1, 1, 1, 1)
    L.new(d.outputs[0], s.inputs[0])
    L.new(s.outputs["Color"], bw.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    r = ramp.color_ramp
    r.interpolation = "LINEAR"
    stops = [(0, hexc(shade)), (max(0, thr - sw), hexc(shade))]
    if mid:
        mc = _mixc(shade, light, .55)
        t2 = thr + .3
        stops += [(thr + sw, mc), (t2 - sw, mc), (t2 + sw, hexc(light)), (1, hexc(light))]
    else:
        stops += [(thr + sw, hexc(light)), (1, hexc(light))]
    r.elements[0].position, r.elements[0].color = stops[0]
    r.elements[1].position, r.elements[1].color = stops[-1]
    for p, c in stops[1:-1]:
        e = r.elements.new(p)
        e.color = c
    L.new(bw.outputs[0], ramp.inputs[0])
    col = ramp.outputs[0]
    if rim:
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
    em = N.new("ShaderNodeEmission")
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    MATS[key] = m
    return m


def soft_scene(floor_light="#6DBB55", floor_shade="#4E9440"):
    """Мягкие тени: широкий солнечный диск, размытая граница тени на земле."""
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.data.angle = math.radians(7)
            for k in ("use_shadow_jitter", "use_soft_shadows"):
                try:
                    setattr(o.data, k, True)
                except Exception:
                    pass
            try:
                o.data.shadow_jitter_overblur = 40
            except Exception:
                pass
        if o.name == "Plane":
            o.data.materials[0] = toon(floor_light, "#55A045", .3, mid=False, sw=.14)


def _frame(a, b):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    f = Vector((0, -1, 0))
    f = (f - d * f.dot(d)).normalized()
    return a, b, d, f, d.cross(f)


def ripple(o, a, b, t0, amp, waves):
    """Гармошка складок у манжеты/щиколотки: радиус волной."""
    a, b, d, f, sd = _frame(a, b)
    L_ = (b - a).length
    bpy.context.view_layer.update()
    mw = o.matrix_world
    inv = mw.inverted()
    for v in o.data.vertices:
        p = mw @ v.co
        t = (p - a).dot(d) / L_
        if t0 < t < 1.05:
            k = min(1.0, (t - t0) / (1 - t0))
            c = a + d * (p - a).dot(d)
            fct = 1 + amp * math.sin(math.pi * waves * k) ** 2 * min(1.0, k * 4)
            v.co = inv @ (c + (p - c) * fct)


def ray_ring(o, a, b, t, angs, lift=.004):
    a, b, d, f, sd = _frame(a, b)
    c = a + (b - a) * t
    bpy.context.view_layer.update()
    inv = o.matrix_world.inverted()
    out = []
    for g in angs:
        g = math.radians(g)
        dv = f * math.cos(g) + sd * math.sin(g)
        ok, loc, nor, _ = o.ray_cast(inv @ (c + dv * .3), inv.to_3x3() @ (-dv))
        if ok:
            out.append(o.matrix_world @ loc + (o.matrix_world.to_3x3() @ nor).normalized() * lift)
    return out


def ring_pts(o, z, n=72, a0=0, a1=360, rad=.7, lift=.004):
    inv = o.matrix_world.inverted()
    out = []
    for k in range(n + 1):
        g = math.radians(a0 + (a1 - a0) * k / n)
        dv = Vector((math.sin(g), -math.cos(g), 0))
        ok, loc, nor, _ = o.ray_cast(inv @ Vector((dv.x * rad, dv.y * rad, z)), inv.to_3x3() @ (-dv))
        if ok:
            out.append(o.matrix_world @ loc + (o.matrix_world.to_3x3() @ nor).normalized() * lift)
    return out


def arange(a0, a1, n):
    return [a0 + (a1 - a0) * k / n for k in range(n + 1)]


def dashes(pts, col, w=.0032, step=1):
    out = []
    for k in range(0, len(pts) - 1, 2 * step):
        out.append(strand([pts[k], pts[min(k + step, len(pts) - 1)]], w, w, flat(col), res=2))
    return out


def stroke(pts, col, w=.005):
    if len(pts) >= 2:
        return [strand(pts, w, w * .45, flat(col), res=4)]
    return []


def ribbed_cuff(el, wr, mat, rib_col, seam_col, r=.062):
    """Манжета-резинка: короткий цилиндр с продольными рубчиками и строчкой."""
    wr, el = Vector(wr), Vector(el)
    d = (el - wr).normalized()
    a, b = wr + d * .014, wr - d * .032
    cf = limb(a, b, r, mat, r * .97, seg=32)
    lines = []
    for k in range(28):
        pp = ray_ring(cf, a, b, .1, [k * 360 / 28], .003) + ray_ring(cf, a, b, .9, [k * 360 / 28], .003)
        if len(pp) == 2:
            lines.append(strand(pp, .0022, .0022, flat(rib_col), res=2))
    return cf, lines


def hem_ribs(hem, z0, z1, col, n=90):
    out = []
    for k in range(n):
        g = 360 * k / n
        pp = ring_pts(hem, z0, 1, g, g + .01) [:1] + ring_pts(hem, z1, 1, g, g + .01)[:1]
        if len(pp) == 2:
            out.append(strand(pp, .0021, .0021, flat(col), res=2))
    return out


def cloth_details(body, hem, arms, legs, C2, kind="hoodie", hood_folds=False):
    """arms: [(s, up, lo, sh, el, wr)], legs: [(s, upl, lol, a, kn, b)]. C2: line, light, seam, cuffmat, legline, leglight, legseam.
    Возвращает (parts_cuffs, lines_arms_legs, lines_torso)."""
    P, LA, LT = [], [], []
    # --- рукава: гармошка у манжеты, складки на локте, шов-пунктир, манжета-резинка
    for s, up, lo, sh, el, wr in arms:
        ripple(lo, el, wr, .5, .075, 2)
        LA += stroke(ray_ring(lo, el, wr, .76, arange(-55, 45, 10)), C2["line"])
        LA += stroke(ray_ring(lo, el, wr, .53, arange(-35, 40, 8)), C2["line"], .0045)
        LA += stroke(ray_ring(lo, el, wr, .64, arange(-40, 10, 6), .005), C2["light"], .0035)
        for t, rng in ((.86, arange(s * 5, s * 70, 6)), (.95, arange(s * 15, s * 60, 5))):
            LA += stroke(ray_ring(up, sh, el, t, rng), C2["line"], .0042)
        LA += stroke(ray_ring(lo, el, wr, .1, arange(s * 10, s * 55, 5)), C2["line"], .004)
        LA += dashes(ray_ring(up, sh, el, .1, arange(0, 360, 60)), C2["seam"])      # пройма
        LA += dashes([p for t in arange(.15, .95, 22) for p in ray_ring(up, sh, el, t, [-s * 90])], C2["seam"])
        LA += dashes([p for t in arange(.08, .45, 12) for p in ray_ring(lo, el, wr, t, [-s * 90])], C2["seam"])
        cf, rl = ribbed_cuff(el, wr, C2["cuffmat"], C2["line"], C2["seam"])
        P.append(cf)
        LA += rl
        LA += dashes(ray_ring(lo, el, wr, .965, arange(0, 360, 50), .005), C2["seam"])
    # --- штаны: складки на колене и гармошка у щиколотки, боковой шов
    for s, upl, lol, a, kn, b in legs:
        ripple(lol, kn, b, .72, .06, 1.5)
        LA += stroke(ray_ring(upl, a, kn, .9, arange(-35, 30, 7)), C2["legline"], .0045)
        LA += stroke(ray_ring(lol, kn, b, .07, arange(-30, 35, 7)), C2["legline"], .0045)
        LA += stroke(ray_ring(lol, kn, b, .86, arange(-50, 40, 9)), C2["legline"], .0045)
        LA += stroke(ray_ring(lol, kn, b, .8, arange(-40, 10, 6), .005), C2["leglight"], .0032)
        if C2.get("legseam"):
            LA += dashes([p for t in arange(.05, .95, 26) for p in ray_ring(upl, a, kn, t, [-s * 90])], C2["legseam"])
            LA += dashes([p for t in arange(.05, .7, 18) for p in ray_ring(lol, kn, b, t, [-s * 90])], C2["legseam"])
    # --- корпус: строчка над резинкой, плечевые швы, резинка низа в рубчик, складки
    LT += dashes(ring_pts(body, .838, 90, -110, 110), C2["seam"])
    LT += hem_ribs(hem, .728, .806, C2["line"])
    for s in (-1, 1):
        LT += dashes(surf_pts(body, dense((s * .09, 0, 1.45), (s * .23, 0, 1.395), 14), view=(0, .45, -1)), C2["seam"])
        if not hood_folds:
            LT += stroke(surf_pts(body, curve3((s * .2, 0, 1.31), (s * .16, 0, 1.25), (s * .12, 0, 1.2), 8, .002)), C2["line"])
            LT += stroke(surf_pts(body, curve3((s * .205, 0, .98), (s * .18, 0, .945), (s * .165, 0, .9), 6, .002)), C2["line"], .0045)
            LT += stroke(surf_pts(body, curve3((s * .235, 0, .87), (s * .205, 0, .85), (s * .19, 0, .835), 6, .002)), C2["line"], .0038)
            LT += stroke(surf_pts(body, curve3((s * .19, 0, 1.3), (s * .15, 0, 1.24), (s * .125, 0, 1.21), 6, .002), lift=.006), C2["light"], .0032)
    if kind == "hoodie":   # строчка по карману
        for a_, b_ in (((-.085, 0, .975), (.085, 0, .975)), ((-.087, 0, .97), (-.133, 0, .865)), ((.087, 0, .97), (.133, 0, .865))):
            LT += dashes(surf_pts(body, dense(a_, b_, 14)), C2["seam"])
    return P, LA, LT
