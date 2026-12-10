# Сцена: 6 героев вместе. Ходьба -> дыхание -> машут -> разговор.
# blender -b <dir>/hood.blend --python anim.py -- <dir> <out_frames> <A-B> [scale%] [samples]
import bpy, sys, os, math, random
from mathutils import Vector, Euler

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT, RNG = a[0], a[1], a[2]
PCT = int(a[3]) if len(a) > 3 else 100
SMP = int(a[4]) if len(a) > 4 else 32
FA, FB = map(int, RNG.split("-"))
os.makedirs(OUT, exist_ok=True)
FPS, N = 24, 240
sc = bpy.context.scene

# --- собрать остальных героев
for tag in ("boy", "teen", "woman", "man", "granny"):
    with bpy.data.libraries.load(os.path.join(SRC, tag + ".blend")) as (src, dst):
        dst.objects = [n for n in src.objects if n not in ("Plane", "cam", "Sun")]
    for o in dst.objects:
        if o is not None and o.type != "LIGHT":
            sc.collection.objects.link(o)
for o in list(bpy.data.objects):
    if o.type == "CAMERA":
        bpy.data.objects.remove(o)

ROW = ["man", "woman", "hood", "teen", "boy", "granny"]
XS = [-2.1, -1.27, -.42, .42, 1.25, 2.1]
P = dict(   # скорость шага, размах, фаза, бодрость
    hood=dict(spd=1.0, A=24, off=0.0, bob=.022, wave=6, talk=0),
    boy=dict(spd=1.18, A=26, off=1.3, bob=.026, wave=0, talk=4),
    teen=dict(spd=1.05, A=23, off=2.1, bob=.02, wave=10, talk=2),
    woman=dict(spd=1.0, A=22, off=.7, bob=.018, wave=3, talk=6),
    man=dict(spd=.95, A=22, off=2.8, bob=.02, wave=12, talk=1),
    granny=dict(spd=.85, A=14, off=1.9, bob=.012, wave=16, talk=3),
)
E = {o.name: o for o in bpy.data.objects if o.type == "EMPTY"}
random.seed(3)


def ss(x):   # плавный шаг 0..1
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def win(f, a, b, r=8):
    return ss((f - a) / r) * (1 - ss((f - (b - r)) / r))


Y0, WEND = 2.7, 86
for tag, x in zip(ROW, XS):
    p = P[tag]
    root = E[tag + ":root"]
    # длина пути: скорость так, чтобы прийти к y=0 к концу ходьбы
    Ws = [1.0 if f < WEND - 12 else 1 - ss((f - (WEND - 12)) / 12) for f in range(N + 2)]
    v = Y0 / sum(Ws[1:WEND + 1])
    y = Y0
    blinks = sorted(random.sample(range(10, N - 6), 5))
    mouth = [o for o in bpy.data.objects if o.get("char") == tag and o.get("mouth")]
    m_state = None
    for f in range(1, N + 1):
        W = Ws[f]
        y -= v * W
        ph = 2 * math.pi * f / FPS * p["spd"] + p["off"]
        sn, cs = math.sin(ph), math.cos(ph)
        R = {}
        # ходьба
        for s in (-1, 1):
            R[f"hip{s}"] = [math.radians(s * p["A"] * sn * W), 0, 0]
            R[f"kn{s}"] = [math.radians(p["A"] * 1.6 * max(0, -s * cs) * W), 0, 0]
            R[f"sh{s}"] = [math.radians(-s * p["A"] * .75 * sn * W), 0, math.radians(0)]
            R[f"el{s}"] = [math.radians(-14 * W - 5), 0, 0]
        R["spine"] = [math.radians(2 * W), 0, math.radians(4 * sn * W)]
        R["pelvis"] = [0, 0, math.radians(-4 * sn * W)]
        R["head"] = [0, 0, math.radians(-3 * sn * W)]
        # дыхание (всегда понемногу)
        br = math.sin(2 * math.pi * f / 62 + p["off"])
        R["spine"][0] += math.radians(1.0 * br)
        for s in (-1, 1):
            R[f"sh{s}"][1] += math.radians(-s * 1.2 * br)
        # машут (правая рука героя = s=-1)
        o_ = p["wave"]
        wv = win(f, 128 + o_, 178 + o_, 9)
        R["sh-1"][1] += math.radians(72 * wv)
        R["el-1"][1] += math.radians((88 + 22 * math.sin(2 * math.pi * f / 9)) * wv)
        R["el-1"][0] += math.radians(10 * wv)
        R["head"][1] += math.radians(-5 * wv)
        R["head"][2] += math.radians(6 * wv * math.sin(f / 12))
        # разговор: жест второй рукой, кивки
        tl = win(f, 184 + p["talk"], N + 20, 8)
        R["sh1"][0] += math.radians(-18 * tl)
        R["el1"][0] += math.radians((-58 + 12 * math.sin(2 * math.pi * f / 20 + p["off"])) * tl)
        R["el1"][2] += math.radians(10 * tl)
        R["head"][0] += math.radians(4 * math.sin(2 * math.pi * f / 13 + p["off"]) * tl)
        R["head"][2] += math.radians(7 * math.sin(2 * math.pi * f / 47 + p["off"]) * tl)
        for k, r in R.items():
            e = E[f"{tag}:{k}"]
            e.rotation_euler = Euler(r)
            e.keyframe_insert("rotation_euler", frame=f)
        root.location = (x, y, 0)
        root.keyframe_insert("location", frame=f)
        pel = E[tag + ":pelvis"]
        if not hasattr(pel, "_z0"):
            pass
        pz = p["bob"] * W * (abs(cs) - .5) + .004 * br * (1 - W)
        pel.delta_location = (0, 0, pz)
        pel.keyframe_insert("delta_location", frame=f)
        # моргание
        bk = any(b <= f <= b + 2 for b in blinks)
        for s in (-1, 1):
            e = E[f"{tag}:eye{s}"]
            e.scale = (1, 1, .12 if bk else 1)
            e.keyframe_insert("scale", frame=f)
        # рот
        if tl > .5:
            st = "open" if (f // 3 + hash(tag)) % 3 != 0 and random.random() > .25 else "closed"
        else:
            st = "open" if tag == "boy" or wv > .5 else "closed"
        if st != m_state:
            for o in mouth:
                o.hide_render = o["mouth"] != st
                o.keyframe_insert("hide_render", frame=f)
            m_state = st
for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action:
        try:
            for fc in o.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT" if fc.data_path == "hide_render" else "LINEAR"
        except Exception:
            pass

# --- камера: медленный наезд
cd = bpy.data.cameras.new("cam")
cd.lens = 35
cam = bpy.data.objects.new("cam", cd)
sc.collection.objects.link(cam)
sc.camera = cam
tgt = Vector((0, 0, 1.22))
cam.rotation_mode = "QUATERNION"
for f in (1, N):
    k = ss((f - 1) / (N - 1))
    cam.location = Vector((0, -7.4 + .9 * k, 1.5))
    cam.rotation_quaternion = (tgt - cam.location).to_track_quat("-Z", "Y")
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)

sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.resolution_percentage = PCT
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, N
try:
    sc.eevee.taa_render_samples = SMP
except Exception:
    pass
sc.render.image_settings.file_format = "PNG"
for f in range(FA, FB + 1):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT, f"f_{f:05d}.png")
    bpy.ops.render.render(write_still=True)
    print("CHECK frame", f)
