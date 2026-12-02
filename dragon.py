import colorsys
import math
import time
import tkinter
import turtle

W, H = 960, 960
DX, DY = (1, 0, -1, 0), (0, 1, 0, -1)
def fold(n):
    turns = []
    for _ in range(n):
        turns = turns + [1] + [-t for t in reversed(turns)]
    return turns


def walk(turns, d=0):
    x = y = 0
    pts = [(0, 0)]
    for t in turns + [0]:
        x += DX[d]
        y += DY[d]
        pts.append((x, y))
        d = (d - t) % 4
    return pts


def fitter(paths):
    xs = [p[0] for ps in paths for p in ps]
    ys = [p[1] for ps in paths for p in ps]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1)
    s = min(W, H) * 0.78 / span
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    return s, lambda p: ((p[0] - cx) * s, (p[1] - cy) * s - 15)


def ease(u):
    return u * u * (3 - 2 * u)

PALETTES = [
    ("Neon", lambda u: (u, 0.6, 1.0)),
    ("Rainbow", lambda u: colorsys.hsv_to_rgb(0.83 * u, 0.75, 1.0)),
    ("Fire", lambda u: colorsys.hsv_to_rgb(0.15 * u, 1.0 - 0.3 * u, 1.0)),
    ("Ice", lambda u: colorsys.hsv_to_rgb(0.48 + 0.2 * u, 0.4 + 0.5 * u, 1.0)),
    ("Gold", lambda u: colorsys.hsv_to_rgb(0.08 + 0.06 * u, 0.9 - 0.5 * u, 1.0)),
]


def dim(c, k):
    return tuple(v * k for v in c)

screen = turtle.Screen()
screen.setup(W, H)
screen.title("Dragon Curve")
screen.bgcolor("black")
screen.colormode(1.0)
screen.tracer(0)


def make_pen():
    t = turtle.Turtle(visible=False)
    t.speed(0)
    t.penup()
    return t


glow, core, hud = make_pen(), make_pen(), make_pen()
state = {"folds": 12, "pal": 0, "quad": False, "glow": True, "gen": 0, "mode": "unfold"}


def show_hud(title):
    hud.clear()
    hud.goto(0, H / 2 - 60)
    hud.color(0.9, 0.9, 0.95)
    hud.write(title, align="center", font=("Consolas", 17, "bold"))
    hud.goto(0, -H / 2 + 30)
    hud.color(0.45, 0.45, 0.55)
    hud.write("Up/Down folds   Space redraw   U unfold   C colours   Q four dragons   G glow   S save",
              align="center", font=("Consolas", 11, "normal"))


def info():
    n = state["folds"]
    name = PALETTES[state["pal"]][0]
    count = f"4 x {2 ** n - 1:,}" if state["quad"] else f"{2 ** n - 1:,}"
    return f"{n} folds  ·  {count} creases  ·  {name}"


def draw_curve(gen):
    """Animate the finished dragon (or four) with a soft glow."""
    n, pal = state["folds"], PALETTES[state["pal"]][1]
    dirs = range(4) if state["quad"] else [0]
    paths = [walk(fold(n), d) for d in dirs]
    s, tf = fitter(paths)
    w = max(1.0, min(4.0, s * 0.3))
    glow.clear(); core.clear()
    show_hud(info())

    total = sum(len(p) - 1 for p in paths)
    step = max(1, total // 260)
    done = 0
    for k, pts in enumerate(paths):
        for t in (glow, core):
            t.penup(); t.goto(tf(pts[0])); t.pendown()
        glow.width(w * 4); core.width(w)
        m = len(pts) - 1
        for i in range(1, m + 1):
            u = (k + i / m) / len(paths)
            c = pal(u)
            p = tf(pts[i])
            if state["glow"]:
                glow.pencolor(dim(c, 0.22)); glow.goto(p)
            core.pencolor(c); core.goto(p)
            done += 1
            if done % step == 0:
                screen.update()
                if state["gen"] != gen:
                    return
        glow.penup(); core.penup()
    screen.update()


def draw_static(pts, label):
    pal = PALETTES[state["pal"]][1]
    s, tf = fitter([pts])
    core.clear(); glow.clear()
    core.width(max(1.0, min(4.0, s * 0.3)))
    m = len(pts) - 1
    chunk = max(1, m // 200)
    core.penup(); core.goto(tf(pts[0])); core.pendown()
    for i in range(1, m + 1):
        if i % chunk == 1 or chunk == 1:
            core.pencolor(pal(i / m))
        core.goto(tf(pts[i]))
    core.penup()
    show_hud(label)
    screen.update()


def unfold(gen):
    state["quad"] = False
    n = state["folds"]
    pts = walk([])
    for k in range(n):
        end = pts[-1]
        back = pts[-2::-1]
        frames = 14 if k < 8 else 8
        for f in range(1, frames + 1):
            a = math.pi / 2 * ease(f / frames)
            ca, sa = math.cos(a), math.sin(a)
            twin = [(end[0] + (x - end[0]) * ca - (y - end[1]) * sa,
                     end[1] + (x - end[0]) * sa + (y - end[1]) * ca) for x, y in back]
            draw_static(pts + twin, f"Unfolding  {k + 1} / {n}")
            if state["gen"] != gen:
                return
            time.sleep(0.02)
        pts = walk(fold(k + 1))
    time.sleep(0.3)
    draw_curve(gen)

running = False


def request(mode="draw"):
    global running
    state["mode"] = mode
    state["gen"] += 1
    if running:
        return
    running = True
    try:
        while True:
            gen = state["gen"]
            (unfold if state["mode"] == "unfold" else draw_curve)(gen)
            if state["gen"] == gen:
                break
    except (turtle.Terminator, tkinter.TclError):
        pass
    finally:
        running = False


def change_folds(d):
    state["folds"] = max(1, min(16, state["folds"] + d))
    request()


def toggle(key):
    state[key] = not state[key]
    request()


def next_palette():
    state["pal"] = (state["pal"] + 1) % len(PALETTES)
    request()


def save():
    screen.getcanvas().postscript(file="dragon.eps")
    show_hud("Saved dragon.eps")
    screen.update()


screen.onkey(lambda: change_folds(1), "Up")
screen.onkey(lambda: change_folds(-1), "Down")
screen.onkey(request, "space")
screen.onkey(lambda: request("unfold"), "u")
screen.onkey(next_palette, "c")
screen.onkey(lambda: toggle("quad"), "q")
screen.onkey(lambda: toggle("glow"), "g")
screen.onkey(save, "s")
screen.listen()

screen.ontimer(lambda: request("unfold"), 100)
screen.mainloop()
