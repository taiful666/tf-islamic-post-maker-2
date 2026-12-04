"""Seamless looping backgrounds for the reel maker (720x1280, 30 fps, 10 s).
Every moving part is periodic in T, so the last frame flows into the first."""
import sys, subprocess, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS, SEC = 720, 1280, 30, 10
N = FPS * SEC
rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def grad(stops):
    """vertical gradient from [(pos, (r,g,b)), ...]"""
    t = (yy[:, :1] / (H - 1))[..., None]
    out = np.zeros((H, 1, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (t >= p0) & (t <= p1)
        k = np.clip((t - p0) / max(1e-6, p1 - p0), 0, 1)
        k = k * k * (3 - 2 * k)
        col = np.array(c0, np.float32) * (1 - k) + np.array(c1, np.float32) * k
        out = np.where(m, col, out)
    return np.repeat(out, W, axis=1)


def glow(cx, cy, r, col, a):
    d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)
    return np.exp(-d2)[..., None] * np.array(col, np.float32) * a


def sprite(r, soft=0.35, ring=0.0):
    s = int(r * 2 + 4)
    y, x = np.mgrid[0:s, 0:s].astype(np.float32) - (s - 1) / 2
    d = np.sqrt(x * x + y * y) / r
    disc = np.clip((1 - d) / soft, 0, 1)
    disc = disc * disc * (3 - 2 * disc)
    if ring:
        disc = disc * (0.75 + ring * np.clip(1 - abs(d - 0.85) / 0.15, 0, 1))
    return disc


def add_sprite(img, sp, cx, cy, col):
    s = sp.shape[0]
    x0, y0 = int(round(cx - s / 2)), int(round(cy - s / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + s), min(H, y0 + s)
    if xa >= xb or ya >= yb:
        return
    img[ya:yb, xa:xb] += sp[ya - y0:yb - y0, xa - x0:xb - x0, None] * col


def periodic_noise(h, w, seed, beta=2.6):
    """smooth noise whose shape drifts and returns to itself after one loop: each Fourier component turns by a whole number of turns"""
    r = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1
    amp = f ** (-beta)
    amp[0, 0] = 0
    ph = r.uniform(0, 2 * np.pi, (h, w))
    turns = r.integers(-1, 2, (h, w)).astype(np.float32)
    turns[turns == 0] = 1
    return amp, ph, turns


def noise_at(spec, t):
    amp, ph, turns = spec
    F = amp * np.exp(1j * (ph + 2 * np.pi * turns * t))
    n = np.real(np.fft.ifft2(F))
    n = (n - n.mean()) / (n.std() + 1e-6)
    return n


def up(a):
    im = Image.fromarray(a.astype(np.float32), mode='F').resize((W, H), Image.BICUBIC)
    return np.asarray(im, np.float32)


def dither():
    return rng.uniform(-0.6, 0.6, (H, W, 1)).astype(np.float32)


def encode(name, frame_fn):
    out = f'/home/claude/bggen/{name}.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'slow', '-crf', '22', '-tune', 'film', '-g', '15', '-keyint_min', '15', '-sc_threshold', '0',
                          '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', out], stdin=subprocess.PIPE)
    for i in range(N):
        f = frame_fn(i / N)
        p.stdin.write(np.clip(f + dither(), 0, 255).astype(np.uint8).tobytes())
        if i == 0:
            Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((180, 320), Image.LANCZOS).save(f'/home/claude/bggen/{name}.jpg', quality=88)
            Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f'/home/claude/bggen/{name}_full.png')
    p.stdin.close()
    p.wait()
    print('done', name, flush=True)


# ---------------- 1. moonlit mosque ----------------
def mosque_mask():
    S = 2
    im = Image.new('L', (W * S, H * S), 0)
    d = ImageDraw.Draw(im)
    base = int(H * 0.9) * S
    gy = H * S

    def dome(cx, w, top, body_h):
        # onion-ish dome: ellipse on a drum, with a finial
        d.rectangle([cx - w * 0.5, top + w * 0.55, cx + w * 0.5, top + w * 0.55 + body_h], fill=255)
        d.ellipse([cx - w * 0.55, top, cx + w * 0.55, top + w * 1.0], fill=255)
        d.polygon([(cx - w * 0.12, top + w * 0.08), (cx, top - w * 0.32), (cx + w * 0.12, top + w * 0.08)], fill=255)
        d.line([(cx, top - w * 0.32), (cx, top - w * 0.55)], fill=255, width=max(2, int(w * 0.03)))
        rr = w * 0.07
        d.ellipse([cx - rr, top - w * 0.62 - rr, cx + rr, top - w * 0.62 + rr], fill=255)

    def minaret(cx, w, top):
        d.rectangle([cx - w / 2, top, cx + w / 2, gy], fill=255)
        for k in (0.28, 0.55):
            y = top + (base - top) * k
            d.rectangle([cx - w * 0.85, y, cx + w * 0.85, y + w * 0.35], fill=255)
        d.polygon([(cx - w * 0.6, top + 2), (cx, top - w * 2.6), (cx + w * 0.6, top + 2)], fill=255)
        d.line([(cx, top - w * 2.6), (cx, top - w * 3.3)], fill=255, width=max(2, int(w * 0.12)))

    # ground and wall (kept low, so the text in the middle stays clear)
    k = 0.62
    wt = base - 95 * S * k
    d.rectangle([0, base, W * S, gy], fill=255)
    d.rectangle([W * S * 0.27, wt, W * S * 0.73, base], fill=255)
    dome(W * S * 0.5, 250 * S * k, wt - 300 * S * k, 300 * S * k - 250 * S * k * 0.55 + 8 * S)
    dome(W * S * 0.355, 120 * S * k, wt - 120 * S * k, 120 * S * k - 120 * S * k * 0.55 + 8 * S)
    dome(W * S * 0.645, 120 * S * k, wt - 120 * S * k, 120 * S * k - 120 * S * k * 0.55 + 8 * S)
    minaret(W * S * 0.22, 30 * S * k, base - 470 * S * k)
    minaret(W * S * 0.78, 30 * S * k, base - 470 * S * k)
    # far hills / second skyline for depth handled separately
    m = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
    # warm windows (arched)
    wi = Image.new('L', (W * S, H * S), 0)
    dw = ImageDraw.Draw(wi)
    for j in range(5):
        cx = W * S * (0.335 + j * 0.0825)
        y0 = base - 62 * S
        dw.rectangle([cx - 7 * S, y0 + 8 * S, cx + 7 * S, y0 + 40 * S], fill=255)
        dw.ellipse([cx - 7 * S, y0, cx + 7 * S, y0 + 15 * S], fill=255)
    win = np.asarray(wi.resize((W, H), Image.LANCZOS), np.float32) / 255
    return m, win


def make_mosque():
    sky = grad([(0, (6, 10, 28)), (0.45, (14, 28, 58)), (0.78, (36, 52, 84)), (1, (48, 56, 80))])
    sky += glow(W * 0.5, H * 0.84, 520, (120, 110, 150), 0.22)          # faint light at the horizon
    mx, my = W * 0.74, H * 0.2
    m, win = mosque_mask()
    # crescent moon
    dm = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
    do = np.sqrt((xx - mx - 26) ** 2 + (yy - my + 14) ** 2)
    moon = np.clip((62 - dm) / 1.6, 0, 1) * np.clip((do - 56) / 1.6, 0, 1)
    moon_col = np.array((255, 244, 214), np.float32)
    hills = up(np.zeros((8, 8)))  # placeholder
    # distant hill line for depth
    hx = np.linspace(0, 2 * np.pi, W)
    hy = H * 0.875 + 12 * np.sin(hx * 1.3 + 0.5) + 9 * np.sin(hx * 3.1 + 1.7)
    hill = np.clip((yy - hy[None, :]) / 2, 0, 1)
    nstar = 260
    sx, sy = rng.uniform(0, W, nstar), rng.uniform(0, H * 0.7, nstar) ** 1.0
    sb = rng.uniform(0.25, 1, nstar) ** 2
    sk = rng.integers(1, 4, nstar)
    sp_ph = rng.uniform(0, 2 * np.pi, nstar)
    sr = rng.uniform(0.9, 2.2, nstar)
    sprites = {}
    cloud = periodic_noise(80, 45, 11, beta=2.4)
    yfade = np.clip(1 - np.abs(yy / H - 0.55) / 0.35, 0, 1)[..., None]

    def frame(t):
        f = sky.copy()
        for i in range(nstar):
            a = sb[i] * (0.55 + 0.45 * math.sin(2 * math.pi * sk[i] * t + sp_ph[i]))
            key = round(sr[i], 1)
            if key not in sprites:
                sprites[key] = sprite(key, soft=0.9)
            add_sprite(f, sprites[key], sx[i], sy[i], np.array((235, 240, 255), np.float32) * a)
        # moon + glow (breathes very slightly)
        b = 1 + 0.04 * math.sin(2 * math.pi * t)
        f += glow(mx, my, 150, (190, 200, 255), 0.30 * b) + glow(mx, my, 60, (255, 240, 210), 0.35 * b)
        f = f * (1 - moon[..., None]) + moon_col * moon[..., None]
        # thin drifting clouds
        n = up(noise_at(cloud, t))
        c = np.clip((n - 0.35) * 0.55, 0, 1)[..., None] * yfade
        f = f * (1 - c * 0.55) + np.array((70, 84, 120), np.float32) * c * 0.55
        # hills, then the mosque
        f = f * (1 - hill[..., None] * 0.9) + np.array((12, 16, 30), np.float32) * hill[..., None] * 0.9
        f = f * (1 - m[..., None]) + np.array((5, 7, 15), np.float32) * m[..., None]
        flick = 0.92 + 0.08 * math.sin(2 * math.pi * 2 * t)
        f += win[..., None] * np.array((255, 180, 90), np.float32) * 0.85 * flick
        f += glow(W * 0.5, H * 0.84, 160, (255, 170, 80), 0.07 * flick)
        return f
    encode('moon-mosque', frame)


# ---------------- 2. golden light ----------------
def make_golden():
    bg = grad([(0, (14, 10, 6)), (0.5, (34, 24, 12)), (1, (20, 14, 8))])
    bg += glow(W * 0.5, H * 0.42, 520, (120, 80, 30), 0.35)
    nb = 46
    bx, by = rng.uniform(-40, W + 40, nb), rng.uniform(-40, H + 40, nb)
    br = rng.uniform(10, 64, nb)
    ax, ay = rng.uniform(15, 55, nb), rng.uniform(25, 80, nb)
    ph = rng.uniform(0, 2 * np.pi, nb)
    pk = rng.integers(1, 3, nb)
    cols = [np.array(c, np.float32) for c in [(255, 200, 110), (255, 224, 160), (255, 170, 70), (255, 236, 200)]]
    bc = [cols[i] for i in rng.integers(0, 4, nb)]
    ba = rng.uniform(0.10, 0.34, nb) * (1.4 - br / 64 * 0.6)
    sps = [sprite(r, soft=0.28, ring=0.25) for r in br]
    # soft light rays from the top
    ang = np.arctan2(xx - W * 0.5, yy + 300)
    rays0 = (0.5 + 0.5 * np.cos(ang * 18)) ** 6 * np.clip(1 - yy / (H * 0.9), 0, 1)
    rays1 = (0.5 + 0.5 * np.cos(ang * 18 + 1.6)) ** 6 * np.clip(1 - yy / (H * 0.9), 0, 1)

    def frame(t):
        f = bg.copy()
        k = 0.5 + 0.5 * math.sin(2 * math.pi * t)
        f += (rays0 * k + rays1 * (1 - k))[..., None] * np.array((255, 200, 120), np.float32) * 0.07
        for i in range(nb):
            a = 2 * math.pi * pk[i] * t + ph[i]
            x = bx[i] + ax[i] * math.sin(a)
            y = by[i] + ay[i] * math.cos(a)
            al = ba[i] * (0.7 + 0.3 * math.sin(a * 2 + 1))
            add_sprite(f, sps[i], x, y, bc[i] * al)
        return f
    encode('golden-light', frame)


# ---------------- 3. geometric pattern ----------------
def make_pattern():
    S = 2
    im = Image.new('L', (W * S, H * S), 0)
    d = ImageDraw.Draw(im)
    s = 150 * S
    lw = 3 * S
    for row in range(-1, H * S // s + 2):
        for col in range(-1, W * S // s + 2):
            cx, cy = col * s + (s / 2 if row % 2 else 0), row * s * 0.5 * 1.0 * 2 / 2 * 2 / 2 * 1.0 + 0
            cy = row * s
            cx = col * s
            r1, r2 = s * 0.42, s * 0.42 * 0.62
            pts = []
            for k in range(16):
                rr = r1 if k % 2 == 0 else r2
                a = math.pi / 8 * k
                pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
            d.line(pts + [pts[0]], fill=255, width=lw, joint='curve')
            oct_ = [(cx + s * 0.2 * math.cos(math.pi / 4 * k + math.pi / 8), cy + s * 0.2 * math.sin(math.pi / 4 * k + math.pi / 8)) for k in range(8)]
            d.line(oct_ + [oct_[0]], fill=255, width=max(2, lw // 2))
            # links to neighbours
            for (dx, dy) in ((1, 0), (0, 1)):
                d.line([(cx + dx * r1, cy + dy * r1), (cx + dx * (s - r1), cy + dy * (s - r1))], fill=255, width=lw)
            # little cross stars between
            mx, my = cx + s / 2, cy + s / 2
            q = s * 0.14
            d.polygon([(mx, my - q), (mx + q * 0.35, my - q * 0.35), (mx + q, my), (mx + q * 0.35, my + q * 0.35), (mx, my + q), (mx - q * 0.35, my + q * 0.35), (mx - q, my), (mx - q * 0.35, my - q * 0.35)], outline=255, width=max(2, lw // 2))
    pat = np.asarray(im.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.4)), np.float32) / 255
    halo = np.asarray(Image.fromarray((pat * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    bg = grad([(0, (3, 22, 17)), (0.5, (6, 40, 30)), (1, (3, 20, 15))])
    bg += glow(W * 0.5, H * 0.45, 560, (30, 110, 80), 0.35)
    vig = (1 - 0.55 * np.clip(((xx - W / 2) ** 2 / (W * 0.75) ** 2 + (yy - H / 2) ** 2 / (H * 0.7) ** 2), 0, 1))[..., None]
    proj = (xx * 0.6 + yy * 0.8)
    L = W * 0.6 + H * 0.8
    gold = np.array((214, 175, 92), np.float32)
    nd = 34
    dx, dy = rng.uniform(0, W, nd), rng.uniform(0, H, nd)
    dax, day = rng.uniform(10, 40, nd), rng.uniform(20, 70, nd)
    dph = rng.uniform(0, 2 * np.pi, nd)
    dsp = [sprite(r, soft=0.8) for r in rng.uniform(1.5, 4, nd)]

    def frame(t):
        f = bg.copy()
        c = -350 + (L + 700) * t                      # a soft band of light sweeps across once per loop (off-screen at the joint)
        sweep = np.exp(-((proj - c) / 260) ** 2)
        breathe = 0.85 + 0.15 * math.sin(2 * math.pi * t)
        a = (0.16 * breathe + 0.55 * sweep) * pat + (0.05 + 0.25 * sweep) * halo
        f = f + a[..., None] * gold
        for i in range(nd):
            ang = 2 * math.pi * t + dph[i]
            add_sprite(f, dsp[i], dx[i] + dax[i] * math.sin(ang), dy[i] + day[i] * math.cos(ang), np.array((255, 220, 150), np.float32) * 0.5 * (0.6 + 0.4 * math.sin(ang * 2)))
        return f * vig
    encode('emerald-pattern', frame)


if __name__ == '__main__':
  which = sys.argv[1:] or ['mosque', 'golden', 'pattern']
  for w in which:
    {'mosque': make_mosque, 'golden': make_golden, 'pattern': make_pattern}[w]()
