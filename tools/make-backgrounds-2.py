"""More calm Islamic backgrounds (illustration style), 720x1280, 30 fps, 10 s seamless loops.
Run: python3 gen2.py dua [quran lanterns desert dawn]   ·   PREVIEW=1 renders only the first frame."""
import os, sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
import importlib
gen = importlib.import_module("make-backgrounds")   # the helpers live in make-backgrounds.py (run from this folder)
W, H, N, xx, yy = gen.W, gen.H, gen.N, gen.xx, gen.yy
grad, glow, sprite, add_sprite, periodic_noise, noise_at, up, encode = gen.grad, gen.glow, gen.sprite, gen.add_sprite, gen.periodic_noise, gen.noise_at, gen.up, gen.encode

PREVIEW = os.environ.get('PREVIEW') == '1'
rng = np.random.default_rng(21)
TAU = 2 * math.pi
S2 = 2  # supersampling for drawn shapes


def run(name, frame):
    if PREVIEW:
        f = frame(0.0)
        Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f'/home/claude/bggen/{name}_full.png')
        print('preview', name, flush=True)
    else:
        encode(name, frame)


def mask_from(draw_fn, blur=0):
    im = Image.new('L', (W * S2, H * S2), 0)
    draw_fn(ImageDraw.Draw(im), S2)
    im = im.resize((W, H), Image.LANCZOS)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(im, np.float32) / 255


def paint(f, m, col, a=1.0):
    m = m[..., None] * a
    return f * (1 - m) + np.array(col, np.float32) * m


def ridge(y0, amps, seed):
    r = np.random.default_rng(seed)
    x = np.linspace(0, 1, W)
    y = np.full(W, y0, np.float32)
    for k, a in enumerate(amps):
        y += a * np.sin(TAU * (k + 1) * 0.6 * x + r.uniform(0, TAU))
    return y


def ridge_mask(y):
    return np.clip((yy - y[None, :]) / 1.5, 0, 1)


def stars(n, ymax, seed, size=(0.8, 2.0)):
    r = np.random.default_rng(seed)
    sx, sy = r.uniform(0, W, n), r.uniform(0, ymax, n)
    sb = r.uniform(0.2, 1, n) ** 2
    sk = r.integers(1, 4, n)
    ph = r.uniform(0, TAU, n)
    sr = np.round(r.uniform(*size, n), 1)
    cache = {}

    def draw(f, t, fade=None):
        for i in range(n):
            a = sb[i] * (0.55 + 0.45 * math.sin(TAU * sk[i] * t + ph[i]))
            if fade is not None:
                a *= fade(sy[i])
            if sr[i] not in cache:
                cache[sr[i]] = sprite(sr[i], soft=0.9)
            add_sprite(f, cache[sr[i]], sx[i], sy[i], np.array((238, 240, 255), np.float32) * a)
    return draw


def motes(n, seed, box, col=(255, 220, 160), amp=(10, 40), r=(1.2, 3.2), a=0.5):
    rg = np.random.default_rng(seed)
    x0, y0 = rg.uniform(box[0], box[2], n), rg.uniform(box[1], box[3], n)
    ax, ay = rg.uniform(*amp, n), rg.uniform(amp[0] * 1.5, amp[1] * 1.5, n)
    ph = rg.uniform(0, TAU, n)
    sps = [sprite(v, soft=0.8) for v in rg.uniform(*r, n)]
    c = np.array(col, np.float32)

    def draw(f, t):
        for i in range(n):
            q = TAU * t + ph[i]
            add_sprite(f, sps[i], x0[i] + ax[i] * math.sin(q), y0[i] + ay[i] * math.cos(q), c * a * (0.55 + 0.45 * math.sin(2 * q)))
    return draw


def poly(d, pts, s, ox, oy, k=1.0, fill=255):
    d.polygon([((ox + x * k) * s, (oy + y * k) * s) for x, y in pts], fill=fill)


# ---------- figures (side view, facing right; ground at y=0, height ~ 200 units) ----------
def person_dua(d, s, ox, oy, k):
    """a person kneeling, sitting on the heels, both hands raised in du'a (silhouette, no face)"""
    P = lambda pts: poly(d, pts, s, ox, oy, k)
    # head with a cap
    d.ellipse([(ox - 20 * k) * s, (oy - 196 * k) * s, (ox + 18 * k) * s, (oy - 156 * k) * s], fill=255)
    P([(-21, -182), (-16, -199), (0, -205), (16, -199), (20, -184)])
    P([(-8, -160), (6, -160), (9, -146), (-10, -146)])                               # neck
    # robe: back, seat on the heels, thighs forward to the knees
    P([(-12, -150), (14, -150), (24, -128), (26, -96), (22, -70), (40, -58), (70, -46), (92, -36), (100, -18), (98, 0),
       (-62, 0), (-66, -14), (-50, -30), (-40, -52), (-32, -80), (-26, -112), (-20, -136)])
    # arms: shoulder → elbow (forward, low) → hands raised to the face
    d.line([((ox + 6 * k) * s, (oy - 136 * k) * s), ((ox + 34 * k) * s, (oy - 96 * k) * s)], fill=255, width=int(20 * k * s))
    d.line([((ox + 34 * k) * s, (oy - 96 * k) * s), ((ox + 54 * k) * s, (oy - 140 * k) * s)], fill=255, width=int(16 * k * s))
    d.ellipse([(ox + 26 * k) * s, (oy - 104 * k) * s, (ox + 42 * k) * s, (oy - 88 * k) * s], fill=255)
    # open cupped palms
    P([(44, -136), (50, -160), (58, -166), (66, -160), (64, -138), (56, -130)])


def person_reading(d, s, ox, oy, k):
    """a person sitting cross-legged, leaning a little forward, reading from a Qur'an on a stand (rehal)"""
    P = lambda pts: poly(d, pts, s, ox, oy, k)
    hx, hy = 14, -168
    d.ellipse([(ox + (hx - 19) * k) * s, (oy + (hy - 19) * k) * s, (ox + (hx + 19) * k) * s, (oy + (hy + 19) * k) * s], fill=255)
    P([(hx - 19, hy - 6), (hx - 13, hy - 22), (hx + 2, hy - 27), (hx + 16, hy - 20), (hx + 19, hy - 6)])
    P([(0, -152), (16, -152), (20, -138), (-2, -136)])
    # robe with the crossed legs
    P([(-6, -146), (20, -142), (34, -118), (38, -88), (36, -58), (66, -40), (96, -28), (104, -10), (98, 0), (-74, 0), (-80, -14),
       (-62, -32), (-38, -48), (-30, -80), (-24, -116)])
    # arms to the book
    d.line([((ox + 18 * k) * s, (oy - 130 * k) * s), ((ox + 50 * k) * s, (oy - 92 * k) * s)], fill=255, width=int(18 * k * s))
    d.line([((ox + 50 * k) * s, (oy - 92 * k) * s), ((ox + 84 * k) * s, (oy - 98 * k) * s)], fill=255, width=int(14 * k * s))
    # rehal (X stand) and the open book
    d.line([((ox + 104 * k) * s, (oy - 0) * s), ((ox + 150 * k) * s, (oy - 86 * k) * s)], fill=255, width=int(8 * k * s))
    d.line([((ox + 150 * k) * s, (oy - 0) * s), ((ox + 104 * k) * s, (oy - 86 * k) * s)], fill=255, width=int(8 * k * s))
    P([(86, -92), (127, -84), (127, -104), (92, -116)])
    P([(127, -84), (168, -92), (162, -116), (127, -104)])


def lantern_rgba(scale=1.0):
    """a Ramadan lantern (fanous): dark metal frame with warm glass, drawn once and swung each frame"""
    w, h = int(150 * scale), int(330 * scale)
    S = 3
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w * S / 2
    u = scale * S
    metal = (28, 20, 14, 255)
    glass = (255, 196, 110, 235)
    # ring and cap
    d.ellipse([cx - 9 * u, 0, cx + 9 * u, 18 * u], outline=metal, width=int(4 * u))
    d.polygon([(cx - 8 * u, 16 * u), (cx + 8 * u, 16 * u), (cx + 34 * u, 58 * u), (cx - 34 * u, 58 * u)], fill=metal)
    d.rectangle([cx - 42 * u, 58 * u, cx + 42 * u, 70 * u], fill=metal)
    # glass body: widening then narrowing
    body = [(cx - 36 * u, 70 * u), (cx + 36 * u, 70 * u), (cx + 56 * u, 150 * u), (cx + 46 * u, 230 * u), (cx - 46 * u, 230 * u), (cx - 56 * u, 150 * u)]
    d.polygon(body, fill=glass)
    # frame ribs and arches
    for xo in (-56, -19, 19, 56):
        d.line([(cx + xo * 0.64 * u, 70 * u), (cx + xo * u, 150 * u), (cx + xo * 0.82 * u, 230 * u)], fill=metal, width=int(4 * u))
    d.line([(cx - 56 * u, 150 * u), (cx + 56 * u, 150 * u)], fill=metal, width=int(4 * u))
    for xo in (-37, 0, 37):
        d.arc([cx + (xo - 15) * u, 86 * u, cx + (xo + 15) * u, 130 * u], 180, 360, fill=metal, width=int(3 * u))
        d.arc([cx + (xo - 13) * u, 168 * u, cx + (xo + 13) * u, 206 * u], 180, 360, fill=metal, width=int(3 * u))
    # base and the finial
    d.polygon([(cx - 50 * u, 230 * u), (cx + 50 * u, 230 * u), (cx + 26 * u, 262 * u), (cx - 26 * u, 262 * u)], fill=metal)
    d.polygon([(cx - 8 * u, 262 * u), (cx + 8 * u, 262 * u), (cx, 300 * u)], fill=metal)
    d.ellipse([cx - 6 * u, 298 * u, cx + 6 * u, 310 * u], fill=metal)
    return im.resize((w, h), Image.LANCZOS)


def lantern_layer(lan, cxp, top, chain, angle):
    """returns (rgba float array of the frame, glow center) for a lantern hanging from (cxp, top) on a chain, swung by angle (deg)"""
    lw, lh = lan.size
    tot = Image.new('RGBA', (lw * 2, (chain + lh) * 2), (0, 0, 0, 0))
    px = lw  # pivot at top center
    dd = ImageDraw.Draw(tot)
    dd.line([(px, 0), (px, chain)], fill=(40, 30, 20, 255), width=3)
    tot.alpha_composite(lan, (px - lw // 2, chain))
    rot = tot.rotate(angle, resample=Image.BICUBIC, center=(px, 0))
    a = math.radians(angle)
    gx = cxp + math.sin(a) * (chain + lh * 0.45)
    gy = top + math.cos(a) * (chain + lh * 0.45)
    return rot, (int(cxp - px), int(top)), (gx, gy)


# ================= 1. du'a on a hill at sunset =================
def make_dua():
    sky = grad([(0, (34, 24, 66)), (0.35, (98, 58, 104)), (0.62, (222, 124, 96)), (0.74, (252, 186, 120)), (1, (252, 200, 140))])
    sunx, suny = W * 0.62, H * 0.745
    far = ridge(H * 0.735, [10, 6, 3], 1)
    mid = ridge(H * 0.79, [14, 8, 4], 2)
    near_y = ridge(H * 0.86, [18, 6], 3)
    near_y = near_y - 26 * np.exp(-((np.linspace(0, 1, W) - 0.3) / 0.18) ** 2)   # a little rise where the person sits
    mf, mm, mn = ridge_mask(far), ridge_mask(mid), ridge_mask(near_y)
    px, py = W * 0.3, near_y[int(W * 0.3)] + 6
    fig = mask_from(lambda d, s: person_dua(d, s, px, py, 0.78))
    cloud = periodic_noise(90, 50, 5, beta=2.5)
    cfade = np.clip(1 - np.abs(yy / H - 0.25) / 0.2, 0, 1)
    # grass on the near hill
    nb = 260
    gx = rng.uniform(0, W, nb)
    gh = rng.uniform(10, 34, nb)
    gph = gx / W * TAU * 2

    def frame(t):
        f = sky.copy()
        b = 1 + 0.06 * math.sin(TAU * t)
        f += glow(sunx, suny, 330, (255, 170, 110), 0.55 * b) + glow(sunx, suny, 90, (255, 236, 200), 0.75 * b)
        n = up(noise_at(cloud, t))
        c = (np.clip((n - 0.2) * 0.6, 0, 1) * cfade)[..., None]
        f = f * (1 - c * 0.5) + np.array((250, 170, 150), np.float32) * c * 0.5
        f = paint(f, mf, (150, 92, 120), 0.85)
        f = paint(f, mm, (92, 56, 92), 0.92)
        f = paint(f, mn, (36, 22, 44))
        # grass blades swaying in a soft wave
        gm = Image.new('L', (W * 2, H * 2), 0)
        dd = ImageDraw.Draw(gm)
        for i in range(nb):
            base = near_y[int(gx[i]) % W] + 4
            sw = 6 * math.sin(TAU * t + gph[i])
            dd.line([(gx[i] * 2, base * 2), ((gx[i] + sw * 0.5) * 2, (base - gh[i] * 0.55) * 2), ((gx[i] + sw) * 2, (base - gh[i]) * 2)], fill=255, width=3)
        g = np.asarray(gm.resize((W, H), Image.LANCZOS), np.float32) / 255
        f = paint(f, g, (36, 22, 44))
        f = paint(f, fig, (24, 14, 30))
        f += glow(px + 40, py - 140, 120, (255, 190, 140), 0.05 * b)   # a faint warm light on the raised hands
        return f
    run('dua-hill', frame)


# ================= 2. reading the Qur'an by a window =================
def make_quran():
    wall = grad([(0, (16, 22, 30)), (0.6, (24, 30, 38)), (1, (14, 16, 20))])
    # pointed arch window
    wx, wtop, wbot, ww = W * 0.5, H * 0.12, H * 0.62, 300

    def win(d, s):
        d.rectangle([(wx - ww / 2) * s, (wtop + ww * 0.55) * s, (wx + ww / 2) * s, wbot * s], fill=255)
        pts = []
        for k in range(41):
            a = k / 40
            # two arcs meeting at a point (ogee-ish pointed arch)
            x = wx - ww / 2 + ww * a
            y = wtop + ww * 0.55 - (ww * 0.55) * math.sin(math.pi * a) ** 0.6
            pts.append((x * s, y * s))
        pts[20] = (wx * s, (wtop - 8) * s)
        d.polygon(pts + [((wx + ww / 2) * s, (wtop + ww * 0.55) * s), ((wx - ww / 2) * s, (wtop + ww * 0.55) * s)], fill=255)
    wm = mask_from(win)
    frame_m = np.clip(mask_from(win, blur=0) - mask_from(lambda d, s: win_inner(d, s), 0), 0, 1)
    night = grad([(0, (10, 18, 46)), (1, (30, 46, 84))])
    mx, my = wx + 70, wtop + 150
    dm = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
    do = np.sqrt((xx - mx - 16) ** 2 + (yy - my + 9) ** 2)
    moon = np.clip((38 - dm) / 1.4, 0, 1) * np.clip((do - 34) / 1.4, 0, 1)
    st = stars(70, H * 0.62, 4)
    floor_y = H * 0.86
    floor = np.clip((yy - floor_y) / 2, 0, 1)
    fig = mask_from(lambda d, s: person_reading(d, s, W * 0.34, floor_y + 2, 0.9))
    lan = lantern_rgba(0.62)
    dust = motes(40, 9, (W * 0.35, H * 0.3, W * 0.95, H * 0.85), amp=(8, 30), a=0.35)
    # light beam from the window to the floor
    beam = np.clip(1 - np.abs(xx - (wx + (yy - wbot) * 0.25)) / (ww * 0.6 + (yy - wbot) * 0.3), 0, 1) * np.clip((yy - wbot) / 40, 0, 1) * np.clip((H * 0.98 - yy) / 200, 0, 1)

    def frame(t):
        f = wall.copy()
        inside = night.copy()
        st(inside, t)
        inside += glow(mx, my, 110, (190, 205, 255), 0.4 * (1 + 0.04 * math.sin(TAU * t)))
        inside = inside * (1 - moon[..., None]) + np.array((255, 246, 220), np.float32) * moon[..., None]
        f = f * (1 - wm[..., None]) + inside * wm[..., None]
        f = paint(f, frame_m, (40, 36, 34))
        f += beam[..., None] * np.array((140, 160, 220), np.float32) * 0.07
        f = paint(f, floor, (20, 18, 18))
        # lantern on the right, swinging very slightly, flickering warm light
        ang = 2.2 * math.sin(TAU * t)
        rot, pos, (gx, gy) = lantern_layer(lan, W * 0.8, 0, int(H * 0.36), ang)
        fl = 1 + 0.06 * math.sin(TAU * 3 * t) + 0.04 * math.sin(TAU * 5 * t + 1)
        f += glow(gx, gy, 330, (255, 170, 80), 0.20 * fl) + glow(gx, gy, 90, (255, 210, 140), 0.35 * fl)
        f += glow(W * 0.42, floor_y - 90, 220, (255, 170, 90), 0.10 * fl)          # warm light on the reader
        im = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).convert('RGBA')
        im.alpha_composite(rot, (max(0, pos[0]), pos[1]) if pos[0] >= 0 else (0, pos[1]))
        f = np.asarray(im.convert('RGB'), np.float32)
        f = paint(f, fig, (8, 8, 10))
        dust(f, t)
        return f
    run('quran-window', frame)


def win_inner(d, s):
    wx, wtop, wbot, ww = W * 0.5, H * 0.12, H * 0.62, 300 - 24
    wt = wtop + 14
    d.rectangle([(wx - ww / 2) * s, (wt + ww * 0.55) * s, (wx + ww / 2) * s, (wbot - 12) * s], fill=255)
    pts = []
    for k in range(41):
        a = k / 40
        x = wx - ww / 2 + ww * a
        y = wt + ww * 0.55 - (ww * 0.55) * math.sin(math.pi * a) ** 0.6
        pts.append((x * s, y * s))
    pts[20] = (wx * s, (wt - 6) * s)
    d.polygon(pts, fill=255)
    # window bars
    d.rectangle([(wx - 3) * s, (wt + 10) * s, (wx + 3) * s, (wbot - 12) * s], fill=0)
    d.rectangle([(wx - ww / 2) * s, (wt + ww * 0.95) * s, (wx + ww / 2) * s, (wt + ww * 0.95 + 6) * s], fill=0)


# ================= 3. hanging lanterns =================
def make_lanterns():
    bg = grad([(0, (18, 12, 34)), (0.5, (28, 18, 46)), (1, (12, 8, 22))])
    bg += glow(W * 0.5, H * 0.5, 600, (90, 50, 110), 0.25)
    st = stars(90, H * 0.9, 12, size=(0.7, 1.6))
    bok = motes(26, 14, (0, 0, W, H), col=(255, 190, 120), amp=(10, 30), r=(10, 34), a=0.10)
    L = [(W * 0.13, 0, int(H * 0.08), 0.62, 0.0, 3.0), (W * 0.87, 0, int(H * 0.16), 0.55, 1.7, 2.6),
         (W * 0.28, 0, int(H * 0.02), 0.42, 3.1, 3.4), (W * 0.72, 0, int(H * 0.05), 0.40, 4.4, 3.2)]
    lans = [lantern_rgba(sc) for (_, _, _, sc, _, _) in L]
    cx, cy = W * 0.5, H * 0.17

    def frame(t):
        f = bg.copy()
        st(f, t)
        bok(f, t)
        f += glow(cx, cy, 70, (255, 236, 200), 0.0)
        glows = []
        layers = []
        for (x, top, chain, sc, ph, amp), lan in zip(L, lans):
            ang = amp * math.sin(TAU * t + ph)
            rot, pos, (gx, gy) = lantern_layer(lan, x, top, chain, ang)
            fl = 1 + 0.07 * math.sin(TAU * 3 * t + ph) + 0.04 * math.sin(TAU * 7 * t + ph * 2)
            f += glow(gx, gy, 260 * sc, (255, 160, 70), 0.30 * fl) + glow(gx, gy, 70 * sc, (255, 220, 160), 0.45 * fl)
            layers.append((rot, pos))
        im = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).convert('RGBA')
        for rot, pos in layers:
            x0 = pos[0]
            if x0 < 0:
                rot = rot.crop((-x0, 0, rot.size[0], rot.size[1]))
                x0 = 0
            im.alpha_composite(rot, (x0, pos[1]))
        return np.asarray(im.convert('RGB'), np.float32)
    run('lanterns', frame)


# ================= 4. desert night =================
def make_desert():
    sky = grad([(0, (6, 8, 22)), (0.5, (18, 22, 52)), (0.72, (52, 46, 82)), (0.8, (96, 70, 90)), (1, (60, 44, 50))])
    # a soft band of the milky way
    band = up(np.abs(noise_at(periodic_noise(64, 36, 30, beta=1.6), 0.0))) * np.exp(-((xx * 0.55 + yy * 0.35 - H * 0.36) / 140) ** 2)
    sky += np.clip(band, 0, 3)[..., None] * np.array((60, 60, 90), np.float32) * 0.35
    st = stars(380, H * 0.74, 31, size=(0.6, 1.8))
    d1, d2, d3 = ridge(H * 0.74, [16, 10, 5], 41), ridge(H * 0.8, [26, 12, 6], 42), ridge(H * 0.88, [34, 14], 43)
    m1, m2, m3 = ridge_mask(d1), ridge_mask(d2), ridge_mask(d3)
    # shading on the dunes: lighter near the ridge line
    sh2 = np.clip(1 - (yy - d2[None, :]) / 90, 0, 1) * m2
    sh3 = np.clip(1 - (yy - d3[None, :]) / 110, 0, 1) * m3
    # a small mosque far away on the first dune line
    mxp = W * 0.7
    myp = d1[int(mxp)] + 3

    def mos(d, s):
        k = 0.22
        d.rectangle([(mxp - 70 * k) * s, (myp - 60 * k) * s, (mxp + 70 * k) * s, myp * s], fill=255)
        d.ellipse([(mxp - 45 * k) * s, (myp - 140 * k) * s, (mxp + 45 * k) * s, (myp - 50 * k) * s], fill=255)
        for xo in (-95, 95):
            d.rectangle([(mxp + xo * k - 6 * k) * s, (myp - 200 * k) * s, (mxp + xo * k + 6 * k) * s, myp * s], fill=255)
            d.polygon([((mxp + xo * k - 9 * k) * s, (myp - 200 * k) * s), ((mxp + xo * k) * s, (myp - 240 * k) * s), ((mxp + xo * k + 9 * k) * s, (myp - 200 * k) * s)], fill=255)
    mm = mask_from(mos)
    mx, my = W * 0.26, H * 0.2
    dm = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
    do = np.sqrt((xx - mx + 22) ** 2 + (yy - my + 12) ** 2)
    moon = np.clip((50 - dm) / 1.5, 0, 1) * np.clip((do - 45) / 1.5, 0, 1)
    haze = periodic_noise(70, 40, 44, beta=2.2)
    hfade = np.clip(1 - np.abs(yy / H - 0.86) / 0.12, 0, 1)

    def frame(t):
        f = sky.copy()
        st(f, t)
        b = 1 + 0.05 * math.sin(TAU * t)
        f += glow(mx, my, 160, (190, 200, 255), 0.25 * b)
        f = f * (1 - moon[..., None]) + np.array((255, 244, 214), np.float32) * moon[..., None]
        f = paint(f, m1, (40, 30, 46))
        f = paint(f, mm, (22, 16, 28))
        f += glow(mxp, myp - 12, 40, (255, 190, 110), 0.25 * (0.9 + 0.1 * math.sin(TAU * 2 * t)))
        f = paint(f, m2, (62, 44, 50))
        f += (sh2 * 0.35)[..., None] * np.array((150, 120, 130), np.float32)
        f = paint(f, m3, (30, 22, 28))
        f += (sh3 * 0.25)[..., None] * np.array((120, 96, 100), np.float32)
        n = up(noise_at(haze, t))
        c = (np.clip((n + 0.2) * 0.35, 0, 1) * hfade)[..., None]
        f = f * (1 - c * 0.35) + np.array((150, 120, 140), np.float32) * c * 0.35
        return f
    run('desert-night', frame)


# ================= 5. dawn over minarets =================
def make_dawn():
    sky = grad([(0, (120, 150, 196)), (0.4, (214, 190, 206)), (0.66, (252, 206, 178)), (0.78, (255, 222, 186)), (1, (240, 210, 190))])
    sunx, suny = W * 0.5, H * 0.78
    cloud = periodic_noise(90, 50, 55, beta=2.6)
    cfade = np.clip(1 - np.abs(yy / H - 0.42) / 0.3, 0, 1)

    def city(seed, y0, k, n):
        r = np.random.default_rng(seed)

        def dr(d, s):
            d.rectangle([0, y0 * s, W * s, H * s], fill=255)
            xs = np.linspace(-40, W + 40, n) + r.uniform(-20, 20, n)
            for x in xs:
                kind = r.integers(0, 4)
                hgt = r.uniform(18, 60) * k
                wd = r.uniform(60, 120) * k
                d.rectangle([(x - wd / 2) * s, (y0 - hgt) * s, (x + wd / 2) * s, y0 * s], fill=255)
                if kind != 3:
                    dw = wd * r.uniform(0.6, 0.9)
                    d.ellipse([(x - dw / 2) * s, (y0 - hgt - dw * 0.7) * s, (x + dw / 2) * s, (y0 - hgt + dw * 0.3) * s], fill=255)
                    d.line([(x * s, (y0 - hgt - dw * 0.7) * s), (x * s, (y0 - hgt - dw * 0.95) * s)], fill=255, width=max(2, int(3 * k * s)))
                if kind in (0, 3):
                    mx = x + wd / 2 + 14 * k
                    mh = hgt + r.uniform(90, 160) * k
                    d.rectangle([(mx - 5 * k) * s, (y0 - mh) * s, (mx + 5 * k) * s, y0 * s], fill=255)
                    d.rectangle([(mx - 9 * k) * s, (y0 - mh * 0.75) * s, (mx + 9 * k) * s, (y0 - mh * 0.75 + 6 * k) * s], fill=255)
                    d.polygon([((mx - 8 * k) * s, (y0 - mh) * s), (mx * s, (y0 - mh - 30 * k) * s), ((mx + 8 * k) * s, (y0 - mh) * s)], fill=255)
        return mask_from(dr)
    c1, c2, c3 = city(61, H * 0.84, 0.55, 9), city(62, H * 0.88, 0.8, 7), city(63, H * 0.93, 1.05, 6)
    # a small flock of birds that crosses once per loop (off-screen at the joint)
    nb = 7
    bo = [(rng.uniform(-60, 60), rng.uniform(-40, 40), rng.uniform(0.8, 1.2), rng.uniform(0, TAU)) for _ in range(nb)]

    def frame(t):
        f = sky.copy()
        b = 1 + 0.05 * math.sin(TAU * t)
        f += glow(sunx, suny, 360, (255, 190, 140), 0.45 * b) + glow(sunx, suny, 80, (255, 245, 225), 0.8 * b)
        n = up(noise_at(cloud, t))
        c = (np.clip((n - 0.1) * 0.55, 0, 1) * cfade)[..., None]
        f = f * (1 - c * 0.45) + np.array((255, 226, 222), np.float32) * c * 0.45
        f = paint(f, c1, (176, 150, 176), 0.9)
        f = paint(f, c2, (122, 100, 132), 0.95)
        f = paint(f, c3, (64, 52, 76))
        bm = Image.new('L', (W * 2, H * 2), 0)
        d = ImageDraw.Draw(bm)
        X = -150 + (W + 300) * t
        Y = H * 0.34 - 60 * t
        for (ox, oy, sc, ph) in bo:
            x, y = X + ox, Y + oy + 6 * math.sin(TAU * 4 * t + ph)
            fl = 7 * sc * math.sin(TAU * 6 * t + ph)
            ww = 13 * sc
            d.line([((x - ww) * 2, (y - fl) * 2), (x * 2, y * 2), ((x + ww) * 2, (y - fl) * 2)], fill=255, width=4)
        bmk = np.asarray(bm.resize((W, H), Image.LANCZOS), np.float32) / 255
        f = paint(f, bmk, (70, 56, 80), 0.8)
        return f
    run('dawn-minarets', frame)


if __name__ == '__main__':
    M = {'dua': make_dua, 'quran': make_quran, 'lanterns': make_lanterns, 'desert': make_desert, 'dawn': make_dawn}
    for w in (sys.argv[1:] or list(M)):
        M[w]()
