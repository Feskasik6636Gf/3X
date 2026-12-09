# Lemonade War: два лучших друга открыли лимонадные ларьки друг напротив друга.
R = random.Random(7)


def WA(word, after=0.):
    """Слово, которое звучит после секунды after."""
    nm = lambda x: "".join(c for c in x.lower() if c.isalnum())
    return next(w[1] for w in VOICE["words"] if nm(w[0]) == nm(word) and w[1] >= after)


YEL, YEL2, BLU, BLU2 = "#F2C14E", "#E8A93A", "#3E7FC4", "#2F64A6"
LEMON, WOOD = "#F7E36A", "#B98552"
MOODS["rain"] = ("#AEB8CA", "#8A95AA", .85, "#56627A", "#9EA9BC")

# ================= мир: улица с домами =================
mood(0, "morning"); mood(W("Saturday"), "day", 2.0)
ground()
box(0, 30, 0, 3.4, 80, .03, surf("#6E7480", "tiles", 2.5, "xy", "#767C88"), 0, 0)              # дорога вдоль Y
for k in range(-12, 40):
    box(0, k * 2.0, .03, .12, .9, .01, "#F4F1E6", 0, 0)                                          # разметка
for s in (-1, 1):
    box(s * 3.4, 30, 0, 3.4, 80, .06, surf("#D9D2C3", "tiles", .9, "xy", "#E6E0D3"), 0, 0)      # тротуары
    box(s * 1.72, 30, 0, .12, 80, .1, "#BDB6A8", 0, 0)                                           # бордюр
for i, yy in enumerate((7, 13, 19, 26, 34)):
    for s in (-1, 1):
        house(s * (7.2 + R.uniform(-.3, .6)), yy, 3.6 + R.uniform(-.3, .5), 2.4 + R.uniform(0, .7),
              R.choice(["#F1E3C8", "#E9D2D0", "#D6E4EC", "#E4ECD2", "#F2DDB8"]), R.choice(["#C2573F", "#5A6E9C", "#8A5A9C", "#3F8F6C"]))
        tree(s * (5.0 + R.uniform(0, .6)), yy + 2.8, 1.1 + R.uniform(0, .3))
for s in (-1, 1):
    tree(s * 9.5, 3.5, 1.6); bush(s * 5.4, 2.4, .7); bush(s * 6.2, 2.0, .55)
hills(58, "#86B65C", 5); mountains(75, "#93A9D2", 12); clouds(10, 80, (18, 40), 70, 5)
tufts(40, (-9, 9), (2, 6))


# ================= ларёк =================
def stand(cx, col, col2, js, word="LEMONADE"):
    """Ларёк: стол, передняя панель, кувшин, стаканы. Возвращает все части."""
    parts = []
    for a in (-1, 1):
        for b in (-1, 1):
            parts.append(box(cx + a * .72, .62 + b * .26, 0, .08, .08, .78, dark(WOOD, .2)))
    parts.append(box(cx, .62, .78, 1.6, .66, .07, surf(WOOD, "wood", .5, "xy", dark(WOOD, .15))))
    parts.append(box(cx, .27, .06, 1.62, .06, .72, surf(col, "planks", .7, "xz", light(col, .12)), .016))
    parts.append(text(word, cx, .22, .46, .24, "#FFFFFF"))
    for k in (-1, 1):
        parts.append(box(cx + k * .76, .62, .85, .06, .06, 1.25, dark(WOOD, .25)))
    parts.append(prism([(-1.0, 0), (1.0, 0), (.85, .32), (-.85, .32)], .62, .9, surf(col2, "planks", .5, "xz", "#FFFFFF"), cx, 2.08))
    jug = cyl(cx + js * .56, .62, .85, .13, .34, LEMON if js < 0 else "#BFE3FF", r2=.11); parts.append(jug)
    parts.append(cyl(cx + js * .56, .62, 1.19, .115, .05, "#FFFFFF"))
    cups = [cyl(cx - js * (.62 - i * .17), .5, .85, .06, .16, "#FFFFFF", r2=.07) for i in range(4)]
    return parts, jug, cups


def price(cx, s, col):
    """Табличка с ценой на столбике сбоку. Возвращает (части, надпись)."""
    p = [box(cx, .15, 0, .07, .07, 1.2, dark(WOOD, .25)), box(cx, .15, 1.2, .9, .07, .5, surf(col, "planks", .8, "xz", light(col, .15)))]
    t = text(s, cx, .09, 1.45, .3, "#FFFFFF"); p.append(t)
    return p, t


YX, LX = -3.2, 3.2
Y_parts, Y_jug, Y_cups = stand(YX, YEL, YEL2, -1)
L_parts, L_jug, L_cups = stand(LX, BLU, BLU2, 1)
Yp_parts, Y_tag = price(YX - 1.25, "$1", YEL2)
Lp_parts, L_tag = price(LX + 1.25, "$0.50", BLU2)

# ================= герои =================
you = Actor(-.62, -.35, {"shirt": YEL, "kind": "tunic", "accent": "#FFFFFF", "hat": "cap", "hair": "short", "hair_color": "#5A3524", "skin": "#FBE3CC", "pants": "#3B4A6B"}, .86, dir=1)
leo = Actor(.62, -.35, {"shirt": BLU, "kind": "tunic", "accent": "#9BD0FF", "hat": "none", "hair": "curly", "hair_color": "#2A1B22", "skin": "#E9B892", "pants": "#4A3A2E"}, .86, dir=-1)
cust = Actor(-11, -.7, {"shirt": "#E8604C", "kind": "coat", "accent": "#F2C14E", "hat": "none", "hair": "bun", "hair_color": "#C4CAD6", "skin": "#F9DCC6", "pants": "#5B4A78"}, 1.0, dir=1)

# ---------- хук: вопросы ----------
you.face(0, "happy"); leo.face(0, "happy")
you.face(W("Who") - .1, "smug").turn(W("Who") - .1, 0); leo.face(W("Who") - .1, "smug").turn(W("Who") - .1, 0)
you.turn(W("far") - .2, 1).face(W("far") - .2, "angry").hand(W("far"), "r", .45, 1.0, .25)
leo.turn(W("far") - .1, -1).face(W("far") - .1, "angry").hand(W("far") + .05, "l", -.45, 1.0, .25)
you.rest(W("Sunday") - .6, "r").face(W("friends"), "worried"); leo.rest(W("Sunday") - .6, "l").face(W("friends"), "worried")
mark("?", W("Sunday"), you, size=.45, until=W("Saturday")); mark("?", W("Sunday") + .12, leo, size=.45, until=W("Saturday"))

# ---------- суббота: ты ставишь ларёк ----------
t_sat = W("Saturday")
you.face(t_sat, "happy"); e = you.walk(t_sat + .1, YX + .05, 1.25, dur=1.25); you.turn(e, 0)
leo.face(t_sat, "neutral"); leo.walk(t_sat + .2, 11, 1.25, dur=2.4)
t_set = W("set")
for th in Y_cups:
    th.pop(W("Cold") + .1 + .06 * Y_cups.index(th), .2, None)
for th in L_cups:
    th.show(-1, False); th.show(W("sign") - .1, True)
for i, th in enumerate(Y_parts):
    th.pop(t_set + .03 * i, .25, "pop" if i % 4 == 0 else None)
fx("stars", WA("stand", 10) + .1, YX, .2, 1.6, .9, .5)
you.face(W("Cold"), "smug").hand(W("Cold"), "r", .55, 1.0, .25)
for th in Yp_parts:
    th.pop(W("One"), .25, None)
sfx(W("One"), "ding", .5); fx("lines", W("dollar"), YX - 1.25, .05, 1.45, .55, .35, "#FFF3B8")
you.rest(W("dollar") + .4, "r")

# ---------- Лео тащит синий стол ----------
t_then = W("Then")
leo.p.to(t_then - .5, (11.0, 1.25, 0), .01); leo.dir.to(t_then - .5, -1., .01)
for th in L_parts:
    th.show(-1, False)
legs_top = L_parts[:5]
for th in legs_top:                                         # стол едет вместе с Лео
    x0, y0, z0 = th.p.v0; th.show(t_then - .4, True); th.p.v0 = (x0 + 6.6, y0, z0); th.move(W("drags") - .2, x0, None, None, WA("street", 17) - W("drags") + .2, "smooth")
leo.walk(W("drags") - .2, LX - .05, 1.25, dur=WA("street", 17) - W("drags") + .2)
leo.hand(W("drags") - .2, "l", -.62, .78, .3).face(W("drags"), "smug")
for i in range(5):
    sfx(W("drags") + i * .4, "creak", .25)
leo.rest(WA("street", 17) + .1, "l").turn(WA("street", 17) + .2, 0)
t_sign = W("sign")
for i, th in enumerate(L_parts[5:]):
    th.pop(t_sign - .3 + .025 * i, .25, "pop" if i % 4 == 0 else None)
for th in Lp_parts:
    th.pop(W("fifty"), .25, None)
sfx(W("fifty"), "ding", .5); leo.face(W("fifty"), "laugh").jump(W("fifty"))
you.face(W("fifty") + .2, "shock")

# ---------- первый покупатель ----------
cust.walk(WA("Your", 20) - .8, 0, -.75, dur=W("stops") - WA("Your", 20) + 1.0)
you.face(W("first"), "happy").hand(W("first"), "r", .5, 1.15, .25); leo.face(W("first"), "happy").hand(W("first"), "l", -.5, 1.15, .25)
cust.turn(W("Looks") - .05, -1).face(W("Looks"), "think").turn(W("both") + .05, 1)
cust.walk(W("walks") - .1, LX - .45, -.25, dur=WA("you", 24) - W("walks") + .3)
you.rest(W("walks"), "r").face(W("walks") + .1, "shock").face(WA("you", 24), "sad")
leo.face(W("walks") + .2, "laugh")
coin = flat(hold_coin, LX - .2, .3, .95); coin.pop(WA("you", 24) + .15, .25, "ding")
coin.move(WA("you", 24) + .45, LX - .2, .55, .86, .3)
coin.show(W("So") + .3, False)
cust.walk(W("So") + .1, 12, -.6, dur=2.6)

# ---------- ценовая война ----------
set_text(Y_tag, W("twenty-five"), "$0.25"); sfx(W("twenty-five"), "knock", .7)
Yp_parts[1].turn(W("twenty-five") - .05, ry=-8, dur=.12, ease="out").turn(W("twenty-five") + .12, ry=0, dur=.3, ease="back")
you.face(W("cut"), "angry").hit(W("cut") + .05, "l", -.5, 1.25, 2, .26)
fx("lines", W("twenty-five"), YX - 1.25, .05, 1.45, .55, .35)
set_text(L_tag, W("ten"), "$0.10"); sfx(W("ten"), "knock", .7)
Lp_parts[1].turn(W("ten") - .05, ry=8, dur=.12, ease="out").turn(W("ten") + .12, ry=0, dur=.3, ease="back")
leo.face(W("drops"), "angry").hit(W("drops") + .05, "r", .5, 1.25, 2, .26)
fx("lines", W("ten"), LX + 1.25, .05, 1.45, .55, .35)
you.face(W("ten") + .2, "shock"); leo.face(W("ten") + .5, "smug")

# ---------- лёд и трубочки ----------
t_ice = W("ice")
for i in range(5):
    q = box(YX - .42 + R.uniform(-.05, .05), .62, 1.25, .09, .09, .09, "#CFF1FF", .01)
    q.p.v0 = (q.p.v0[0], .62, 2.2 + i * .25); q.show(-1, False); q.show(t_ice - .3 + i * .08, True)
    q.move(t_ice - .3 + i * .08, None, None, 1.12, .3, "in"); q.show(t_ice + .6, False)
    sfx(t_ice + i * .08, "splash", .25)
you.face(W("add"), "smug").hand(W("add"), "r", .2, 1.4, .25).rest(t_ice + .5, "r")
t_str = W("straws")
for i, c in enumerate(L_cups):
    x0 = c.p.v0[0]

    def straw(p, k=i):
        p.line([(0, 0), (.02, .26), (.08, .30)], .022, "#E8604C" if k % 2 else "#FFFFFF")
    flat(straw, x0, .52, 1.0).pop(t_str - .1 + i * .07, .22, "pop" if i == 0 else None)
leo.face(W("adds"), "smug").jump(t_str)
you.face(t_str + .3, "angry")

# ---------- гигантская вывеска ----------
t_big = W("paint")
big = [box(YX, 1.55, 0, .14, .14, 4.6, dark(WOOD, .25)), box(YX - 1.6, 1.55, 0, .14, .14, 4.6, dark(WOOD, .25)), box(YX + 1.6, 1.55, 0, .14, .14, 4.6, dark(WOOD, .25)),
       box(YX, 1.5, 2.6, 4.0, .1, 2.2, surf(YEL, "planks", .9, "xz", light(YEL, .15)), .02)]
bigt = [text("BEST", YX, 1.42, 4.25, .55, "#E8604C"), text("LEMONADE", YX, 1.42, 3.65, .55, "#FFFFFF"), text("IN TOWN!", YX, 1.42, 3.05, .45, "#E8604C")]
for i, th in enumerate(big + bigt):
    z0 = th.p.v0[2]; th.p.v0 = (th.p.v0[0], th.p.v0[1], z0 - 5.0); th.show(-1, False); th.show(t_big - .2, True)
    th.move(t_big - .2 + .04 * i, None, None, z0, .9, "back")
sfx(t_big, "whoosh", .7); sfx(t_big + .8, "thud", .6); shake(t_big + .8, .04)
you.turn(t_big - .3, 1).hold(t_big - .3, "r", hold_hammer).hit(W("big") - .1, "r", .55, 1.3, 3, .3).hold(W("blocks"), "r", None).rest(W("blocks"), "r").face(W("blocks"), "laugh")


def shade(p):
    p.shape(smooth([(-2.4, -.9), (2.6, -.9), (2.2, .9), (-2.0, 1.1)], n=6), "#6F7D96", 0, form="flat")


sh = flat(shade, 1.6, .9, .07); sh.turn(-1, rx=-90, dur=.01); sh.show(-1, False)
sh.show(W("blocks") - .1, True); sh.p.v0 = (-1.0, .9, .07); sh.move(W("blocks") - .1, 1.7, None, None, .8)
leo.turn(W("blocks"), -1).face(W("blocks") + .1, "shock").hand(W("sun"), "r", .3, 1.62, .25).sweating(W("sun"))

# ---------- колонка Лео ----------
t_sp = W("speaker")
spk = box(LX + .62, .62, .85, .34, .3, .52, "#2A2D3A", .016)
spk.pop(t_sp - .15, .25)


def cones(p):
    for zz, r in ((.38, .1), (.14, .075)):
        p.shape(oval(0, zz, r, n=24), "#555B6E", .01, form="ball"); p.shape(oval(0, zz, r * .4, n=14), "#1C1E26", .006, form="flat")


cn = flat(cones, LX + .62, .46, .85); cn.pop(t_sp - .15, .25, None)
leo.sweating(t_sp - .5, False).rest(t_sp - .3, "r").face(t_sp, "smug")
t_bl = W("blasts")
t_dead = W("dead")


def notes(p, t):
    if not t_bl - .1 <= t < t_dead - .05:
        return
    for i in range(6):
        u = ((t - t_bl) * .7 + i / 6) % 1; x = .25 * math.sin(i * 2.1 + u * 5) + (i % 3 - 1) * .3; z = u * 1.9
        k = .9 * min(1, u * 5) * (1 - u)
        p.push(x, z, 12 * math.sin(t * 4 + i), k)
        p.shape(oval(0, 0, .07, .055, n=16), YEL if i % 2 else "#E8604C", .01, form="ball"); p.line([(.06, 0), (.06, .24), (.14, .19)], .025)
        p.pop()


flat(notes, LX + .62, .4, 1.4, live=True, face_cam=True)
for i in range(int((t_dead - t_bl) / .5)):
    sfx(t_bl + i * .5, "thud", .18)
    spk.size(t_bl + i * .5, 1.08, .08, "out").size(t_bl + i * .5 + .1, 1.0, .2)
you.face(t_bl + .2, "angry").hand(t_bl + .1, "l", -.22, 1.42, .25).hand(t_bl + .1, "r", .22, 1.42, .25)
leo.face(t_bl + .2, "laugh").jump(t_bl + .3, .18)

# ---------- полдень: толпа ----------
t_noon = W("noon")
you.rest(t_noon, "l").rest(t_noon, "r").face(t_noon, "happy"); leo.face(t_noon, "happy")
looks = [{"shirt": c, "hair": h, "hair_color": hc, "skin": sk, "hat": ht} for c, h, hc, sk, ht in
         (("#E8604C", "bun", "#5A3524", "#FBE3CC", "none"), ("#3FA39A", "short", "#2A1B22", "#E9B892", "cap"), ("#8A5A9C", "long", "#C98B4E", "#F9DCC6", "none"),
          ("#5A6E9C", "curly", "#2A1B22", "#C98F62", "none"), ("#E9A23B", "short", "#8C4A2E", "#FBE3CC", "none"), ("#D85C8A", "long", "#2A1B22", "#E9B892", "none"))]
crowd_l = crowd(looks, x=(-1.5, 1.5), y=(-.9, 3.2), n=22, seed=3, size=.95)
crowd_b = crowd(looks, x=(-1.4, 1.4), y=(3.6, 7.5), n=16, seed=5, size=.95)
for i, th in enumerate(crowd_l + crowd_b):
    th.pop(t_noon - .3 + R.uniform(0, 1.2), .25, "step" if i % 5 == 0 else None)
you.face(W("nobody"), "worried").hand(W("nobody"), "r", .55, 1.0, .25); leo.face(W("nobody"), "worried").hand(W("nobody"), "l", -.55, 1.0, .25)
you.face(W("war") - .3, "think"); leo.face(W("war") - .3, "think")
you.rest(W("war") + .3, "r"); leo.rest(W("war") + .3, "l")

# ---------- тучи и дождь ----------
t_cl, t_rain, t_runs = W("clouds"), W("Rain"), W("runs")
mood(t_cl - .2, "rain", 1.4)


def storm(p, t):
    k = clamp((t - t_cl + .3) / 1.5)
    if k <= 0:
        return
    for i in range(7):
        x = -9 + i * 3.1 + 1.2 * math.sin(i * 1.7); z = 1.2 * math.sin(i * 2.3)
        for j in range(5):
            r = (.9 + .35 * math.sin(i * 3 + j)) * k
            p.shape(oval(x + (j - 2) * 1.1, z + .25 * math.sin(j * 1.9 + i), r * 1.6, r, n=20), "#6B7489" if j % 2 else "#7A8398", 0, form="ball")


flat(storm, 0, 24, 9.5, live=True)
t_end_rain = W("Next")


def rain(p, t, seed=0):
    if not t_rain - .4 <= t < t_end_rain:
        return
    r = random.Random(seed)
    for i in range(140):
        x, z0, v = r.uniform(-9, 9), r.uniform(0, 7), r.uniform(7, 10)
        z = 7 - ((7 - z0) + v * t) % 7
        p.line([(x + .05, z + .32), (x, z)], .012, "#DDE6F2")


for k, yy in enumerate((-1.6, 1.0, 3.5, 7.0)):
    flat(lambda p, t, k=k: rain(p, t, k), 0, yy, 0, live=True)
for i in range(6):
    sfx(t_rain + i * .9, "splash", .35)
mark("!", t_rain + .1, you, size=.4, until=t_runs + .6); mark("!", t_rain + .15, leo, size=.4, until=t_runs + .6)
you.face(t_rain, "shock"); leo.face(t_rain, "shock")
for i, th in enumerate(crowd_l + crowd_b):
    x0, y0, _ = th.p.v0; side = -1 if (x0 < 0) else 1; d0 = t_runs - .3 + R.uniform(0, .5)
    th.move(d0, side * 14, y0 + R.uniform(-1, 3), None, 1.4, "in"); th.show(d0 + 1.45, False)
sfx(t_runs, "whoosh", .6)
for i in range(6):
    sfx(t_runs + i * .17, "step", .4)

# ---------- мокрая вывеска, сгоревшая колонка ----------
t_soak = W("soaked")
big[3].turn(t_soak - .1, ry=-9, dur=.8, ease="bounce")
for th in bigt:
    th.move(t_soak - .1, None, None, th.p.v0[2] + 5.0 - .25, 1.0, "in")
    th.turn(t_soak - .1, ry=-9, dur=.8, ease="bounce")
sfx(t_soak, "creak", .8)
fx("poof", t_soak + .2, YX, 1.4, 3.0, 1.0, .5, "#C8D2E0")
t_spd = W("speaker", 2)
fx("spark", t_dead - .1, LX + .62, .4, 1.15, .6, .5); fx("poof", t_dead, LX + .62, .4, 1.4, .7, .9, "#5A5E6A"); sfx(t_dead - .05, "knock", .6)
spk.turn(t_dead, ry=6, dur=.3, ease="back")
leo.face(t_spd, "sad"); you.face(t_soak, "sad")

# ---------- сидят под дождём ----------
t_sit = W("sitting")


def jug_y(p):
    p.shape(rect(.0, -.13, .2, .3, .04), LEMON, .012); p.line(smooth([(.1, -.03), (.18, -.08), (.17, -.2), (.1, -.22)], False, 4), .025)


def jug_b(p):
    p.shape(rect(.0, -.13, .2, .3, .04), "#BFE3FF", .012); p.line(smooth([(-.1, -.03), (-.18, -.08), (-.17, -.2), (-.1, -.22)], False, 4), .025)


def cup(p):
    p.shape([(-.06, .0), (.06, .0), (.05, -.16), (-.05, -.16)], "#FFFFFF", .01)


Y_jug.show(t_sit - .3, False); Y_parts[-1].show(t_sit - .3, False)
you.turn(WA("both", 49) - .2, 0).face(WA("both", 49), "sad").hold(WA("full", 50) - .2, "r", jug_y).hand(WA("full", 50) - .2, "r", .3, .82, .25)
leo.face(WA("both", 49), "sad").sweating(W("both"))

# ---------- Лео переходит улицу ----------
t_cross = W("crosses")
leo.sweating(t_cross, False).face(t_cross, "neutral").hold(t_cross - .1, "l", cup)
leo.walk(t_cross - .1, YX + 1.15, 1.25, dur=W("holds") - t_cross + .05)
leo.turn(W("holds") + .05, -1).hand(W("holds"), "l", -.6, 1.0, .3)
you.turn(W("crosses") + .4, 1).face(W("holds") + .1, "worried")
t_fill = W("fill")
you.face(t_fill - .1, "happy").hand(t_fill - .2, "r", .62, 1.15, .3, rot=-50); fx("spark", t_fill + .2, YX + .75, .85, 1.0, .35, .5, LEMON); sfx(t_fill + .1, "splash", .4)
you.hand(WA("it", 55) + .3, "r", .3, .82, .3, rot=0)
leo.face(t_fill + .2, "happy")
t_he = W("fills")
leo.hold(t_he - .35, "l", jug_b).hand(t_he - .35, "l", -.62, 1.15, .3, rot=50)
you.hold(t_he - .35, "r", cup).hand(t_he - .35, "r", .55, .98, .3, rot=0)
fx("spark", t_he + .15, YX + .7, .85, 1.0, .35, .5, "#BFE3FF"); sfx(t_he + .1, "splash", .4)
leo.face(WA("yours", 56), "laugh"); you.face(WA("yours", 56), "laugh")
leo.hand(WA("yours", 56) + .3, "l", -.4, .75, .3, rot=0)

# ---------- через неделю: один ларёк ----------
tn = W("Next")
mood(tn - .02, "day")
for th in Y_parts + L_parts + Yp_parts + Lp_parts + big + bigt + [spk, cn, sh] + Y_cups + L_cups:
    th.show(tn - .02, False)
you.hold(tn - .02, "r", None).rest(tn - .02, "r").hold(tn - .02, "l", None); leo.hold(tn - .02, "l", None).rest(tn - .02, "l")
you.p.to(tn - .02, (-.55, 1.25, 0), .01); leo.p.to(tn - .02, (.55, 1.25, 0), .01); you.dir.to(tn - .02, 0., .01); leo.dir.to(tn - .02, 0., .01)
you.face(tn, "happy"); leo.face(tn, "happy")
M_parts = []
for a in (-1, 1):
    for b in (-1, 1):
        M_parts.append(box(a * 1.22, .62 + b * .26, 0, .08, .08, .78, dark(WOOD, .2)))
M_parts.append(box(0, .62, .78, 2.6, .66, .07, surf(WOOD, "wood", .5, "xy", dark(WOOD, .15))))
M_parts.append(box(-.65, .27, .06, 1.3, .06, .72, surf(YEL, "planks", .7, "xz", light(YEL, .12)), .016))
M_parts.append(box(.65, .27, .06, 1.3, .06, .72, surf(BLU, "planks", .7, "xz", light(BLU, .12)), .016))
M_parts.append(text("LEMONADE", 0, .22, .46, .28, "#FFFFFF"))
for k in (-1, 1):
    M_parts.append(box(k * 1.26, .62, .85, .06, .06, 1.25, dark(WOOD, .25)))
M_parts.append(prism([(-1.5, 0), (0, 0), (0, .32), (-1.35, .32)], .62, .9, surf(YEL2, "planks", .5, "xz", "#FFFFFF"), 0, 2.08))
M_parts.append(prism([(0, 0), (1.5, 0), (1.35, .32), (0, .32)], .62, .9, surf(BLU2, "planks", .5, "xz", "#FFFFFF"), 0, 2.08))
M_parts += [cyl(-1.0, .62, .85, .13, .34, LEMON, r2=.11), cyl(1.0, .62, .85, .13, .34, "#BFE3FF", r2=.11)]
M_parts += [cyl(-.25 + i * .17, .55, .85, .06, .16, "#FFFFFF", r2=.07) for i in range(4)]
for th in M_parts:
    th.show(-1, False); th.show(tn - .02, True)
names = [box(0, .62, 2.42, 2.3, .08, .5, surf("#FFF6E0", "planks", .8, "xz", "#F7EBCF")), text("YOU  &  LEO", 0, .56, 2.67, .3, "#E8604C")]
for th in names:
    th.pop(W("names"), .3, None)
sfx(W("names"), "ding", .5)
fx("stars", W("names") + .1, 1.3, .5, 2.9, .8, .5)
Mp, M_tag = price(1.95, "$2", "#E8604C")
for th in Mp:
    th.pop(W("dollars") - .05, .3, None)
sfx(W("dollars"), "ding", .6); fx("stars", W("dollars") + .1, 1.95, .05, 1.5, 1.0, .6); fx("lines", W("dollars"), 1.95, .05, 1.45, .6, .35, "#FFF3B8")
queue = crowd(looks, x=(2.4, 7.5), y=(-.3, .4), n=8, seed=11, size=.95, dir=-1)
for th in queue:
    th.show(-1, False); th.show(tn - .02, True)
you.face(WA("price", 60), "smug").hand(WA("price", 60), "r", .5, 1.2, .25); leo.face(WA("price", 60), "smug").hand(WA("price", 60), "l", -.5, 1.2, .25)
you.face(W("dollars") + .1, "laugh").jump(W("dollars") + .2); leo.face(W("dollars") + .1, "laugh").jump(W("dollars") + .25)
you.rest(W("dollars") + .6, "r"); leo.rest(W("dollars") + .6, "l")

# ================= камера =================
cam(0, 0, 1.25, 4.6, dist=8, yaw=6)
cam(W("Who") - .3, 0, 1.25, 3.4, dist=7, yaw=0)
cam(W("How") - .3, -.45, 1.35, 2.5, dist=6, yaw=10)
cam(W("And") - .3, .45, 1.35, 2.5, dist=6, yaw=-10)
cam(W("friends") - .2, 0, 1.4, 3.6, dist=7, yaw=0, pitch=8)
cam(t_sat - .05, 0, 2.6, 16, dist=16, yaw=0, pitch=12, cut=True)
cam(WA("You", 9) - .3, -2.4, 1.35, 5.2, dist=8, yaw=6)
cam(W("Cold") - .3, -3.15, 1.2, 2.6, dist=6, yaw=4)
cam(W("One") - .3, -3.7, 1.35, 3.2, dist=6, yaw=8)
cam(t_then - .3, .4, 1.5, 9.5, dist=10, yaw=-2)
cam(W("drags") - .3, 8.6, 1.3, 5.0, dist=8, yaw=-6, cut=True)
cam(W("drags") + .8, 6.6, 1.3, 5.0, dist=8, yaw=-6)
cam(WA("street", 17) - .2, 3.6, 1.35, 3.8, dist=7, yaw=-4)
cam(W("fifty") - .3, 4.0, 1.4, 3.2, dist=6, yaw=-8)
cam(WA("Your", 20) - .4, -1.5, 1.4, 7.5, dist=9, yaw=0, cut=True)
cam(W("stops") - .2, 0, 1.3, 3.2, y=-.7, dist=6, yaw=4)
cam(W("both") - .2, 0, 1.3, 2.9, y=-.7, dist=6, yaw=-6)
cam(W("walks") - .2, 1.6, 1.35, 5.4, dist=8, yaw=-4)
cam(W("cut") - .3, -3.6, 1.35, 3.4, dist=6, yaw=8, cut=True)
cam(W("cut") + .9, -3.5, 1.35, 3.1, dist=6, yaw=6)
cam(W("drops") - .3, 3.6, 1.35, 3.4, dist=6, yaw=-8, cut=True)
cam(W("drops") + .9, 3.5, 1.35, 3.1, dist=6, yaw=-6)
cam(W("add") - .3, -3.3, 1.15, 2.3, dist=5.5, yaw=4, cut=True)
cam(W("add") + .7, -3.25, 1.15, 2.1, dist=5.5, yaw=2)
cam(W("adds") - .3, 3.3, 1.15, 2.3, dist=5.5, yaw=-4, cut=True)
cam(W("adds") + .8, 3.25, 1.15, 2.1, dist=5.5, yaw=-2)
cam(W("paint") - .3, -2.6, 2.4, 6.8, dist=9, yaw=6, pitch=8, cut=True)
cam(W("blocks") - .3, .4, 2.2, 9.0, dist=11, yaw=0, pitch=10)
cam(W("brings") - .3, 3.5, 1.3, 3.2, dist=6, yaw=-6, cut=True)
cam(W("music") - .3, 2.4, 1.5, 4.8, dist=7, yaw=-10)
cam(t_noon - .3, 0, 2.6, 12.5, dist=15, yaw=0, pitch=14)
cam(W("nobody") - .2, -1.2, 1.5, 7.0, dist=9, yaw=6)
cam(W("watching") - .3, 1.2, 1.6, 7.6, dist=9, yaw=-6)
cam(t_cl - .3, 0, 4.0, 13, dist=13, yaw=0, pitch=2)
cam(t_rain - .2, 0, 2.0, 10, dist=11, yaw=0, pitch=8)
cam(t_runs + .3, 0, 1.8, 11, dist=12, yaw=4, pitch=8)
cam(WA("Your", 45) - .4, -3.0, 2.3, 5.0, dist=8, yaw=6, pitch=6, cut=True)
cam(W("soaked") + .3, -3.0, 2.3, 4.7, dist=8, yaw=4, pitch=6)
cam(W("Leo's") - .3, 3.6, 1.15, 2.8, dist=6, yaw=-6, cut=True)
cam(W("You're") - .3, 0, 1.4, 9.0, dist=10, yaw=0, pitch=6, cut=True)
cam(W("jug") - .4, -3.0, 1.2, 2.8, dist=6, yaw=4)
cam(t_cross - .3, -1.0, 1.3, 6.2, dist=8, yaw=-2)
cam(W("holds") - .3, -2.5, 1.35, 3.6, dist=7, yaw=4)
cam(t_fill - .3, -2.6, 1.3, 2.8, dist=6, yaw=8)
cam(t_he - .3, -2.5, 1.3, 2.8, dist=6, yaw=-8)
cam(tn - .02, 1.2, 1.9, 10.5, dist=12, yaw=-4, pitch=8, cut=True)
cam(W("only") - .2, .6, 1.6, 7.0, dist=9, yaw=0)
cam(W("table", 2) - .4, 0, 1.15, 3.8, dist=6.5, yaw=4)
cam(W("names") - .4, 0, 2.2, 3.6, dist=6.5, yaw=-3)
cam(WA("price", 60) - .3, 1.3, 1.45, 3.4, dist=6.5, yaw=-6)
cam(W("dollars") + .4, .6, 1.5, 5.6, dist=8, yaw=0)
cam(DUR, .6, 1.6, 6.4, dist=8.5, yaw=2)
