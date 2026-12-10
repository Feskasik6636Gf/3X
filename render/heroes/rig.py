# Шарниры (пустышки) для анимации: каждая деталь героя привязана к своему шарниру.
def _segd(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - (a + ab * t)).length


def _emp(name, loc, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = .04
    bpy.context.collection.objects.link(e)
    e.location = loc
    e.rotation_mode = "XYZ"
    bpy.context.view_layer.update()
    if parent:
        e.parent = parent
        e.matrix_parent_inverse = parent.matrix_world.inverted()
    bpy.context.view_layer.update()
    return e


def rig_character(tag, Mu, Ml, Hh, head_objs, eye_objs, eye_c, mouth_open, mouth_closed, S=1.0):
    V = Vector
    up = lambda p: Mu @ V(p)
    lg = lambda p: Ml @ V(p)
    bpy.context.view_layer.update()
    root = _emp(tag + ":root", (0, 0, 0))
    pelvis = _emp(tag + ":pelvis", lg((0, 0, .84)), root)
    spine = _emp(tag + ":spine", up((0, 0, .84)), pelvis)
    head = _emp(tag + ":head", up((0, 0, HC - .19)), spine)
    eyes = {s: _emp(f"{tag}:eye{s}", Mu @ (Hh @ V(eye_c[s])), head) for s in (-1, 1)}
    segs = [(spine, up((0, 0, .7)), up((0, 0, 1.47)), .28 * S)]
    for s in (-1, 1):
        e_, w_, _ = POSE["arms"][s]
        SH, EL, WR = up((s * .26, 0, 1.355)), up(e_), up(w_)
        sh = _emp(f"{tag}:sh{s}", SH, spine)
        el = _emp(f"{tag}:el{s}", EL, sh)
        segs += [(sh, SH, EL, .085 * S), (el, EL, WR + (WR - EL).normalized() * .16 * S, .085 * S)]
        k_, an, _, _ = POSE["legs"][s]
        A, K = lg((s * .105, 0, .84)), lg(k_)
        B = lg((an[0], an[1], an[2] if an[2] is not None else FZ + .09))
        hp = _emp(f"{tag}:hip{s}", A, pelvis)
        kn = _emp(f"{tag}:kn{s}", K, hp)
        segs += [(hp, A, K, .08 * S), (kn, K, B + V((0, -.09 * S, -.1 * S)), .11 * S)]
    for o in mouth_open:
        o["mouth"] = "open"
    for o in mouth_closed:
        o["mouth"] = "closed"
    eye_of = {o: s for s in (-1, 1) for o in eye_objs[s]}
    for o in list(bpy.data.objects):
        if o.type not in ("MESH", "CURVE") or o.name == "Plane" or o.parent:
            continue
        o["char"] = tag
        if o in eye_of:
            piv = eyes[eye_of[o]]
        elif o in head_objs:
            piv = head
        else:
            mw = o.matrix_world
            c = mw @ (sum((V(b) for b in o.bound_box), V()) / 8)
            piv = min(segs, key=lambda g: _segd(c, g[1], g[2]) - g[3])[0]
        o.parent = piv
        o.matrix_parent_inverse = piv.matrix_world.inverted()
    bpy.context.view_layer.update()
    return root
