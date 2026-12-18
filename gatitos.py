# -*- coding: utf-8 -*-
"""
Gatitos Saltarines - plataformero cooperativo en pixel art (1 a 4 jugadores locales).

Controles:
  Jugador 1: A / D moverse, W saltar
  Jugador 2: Flechas izquierda / derecha, Flecha arriba saltar
  Jugador 3: J / L moverse, I saltar
  Jugador 4: Numpad 4 / 6 moverse, Numpad 8 saltar
  Mandos: el mando N controla al jugador N (stick / cruceta + botón A)
  ESC pausa (volumen de música y efectos), R reinicia el nivel, M silenciar,
  F11 pantalla completa
"""
import array
import json
import math
import os
import random
import struct
import sys
import threading

import pygame

W, H = 320, 192
TILE = 16
COLS, ROWS = 20, 12
FPS = 60

GRAVITY = 0.35
MAX_FALL = 7.0
JUMP_VEL = -6.2
RUN_SPEED = 1.7
YARN_VEL = -9.0

# ---------------------------------------------------------------------------
# Niveles (20 x 12).  # tierra  B ladrillo  - plataforma  ^ pinchos
# f pescado  m ratón  y ovillo (rebota)  D puerta  S salida de los gatos
# ---------------------------------------------------------------------------
LEVELS = [
    ("El jardín", [
        "....................",
        "....................",
        "....................",
        "....................",
        "........ffff........",
        ".......------.......",
        "....................",
        "..f.............f...",
        ".----.........-----.",
        "....................",
        ".S......f..m......D.",
        "####################",
    ]),
    ("Ovillos y pinchos", [
        "....................",
        "....................",
        "...............f....",
        "..f...........---...",
        ".---................",
        "........fff.........",
        ".......BBBBB........",
        "....................",
        "...............f....",
        "...........-----....",
        ".S...y...^^^.....D..",
        "####################",
    ]),
    ("Cacería de ratones", [
        "....................",
        "....................",
        "....................",
        ".f................f.",
        "###..............###",
        "....................",
        ".....f..m...f.......",
        "....BBBBBBBBBBB.....",
        "....................",
        "..--................",
        ".S..f.....m....f.D..",
        "####################",
    ]),
    ("La gran escalada", [
        "....................",
        "....................",
        "................f.D.",
        "...............#####",
        "..........--........",
        "...f................",
        "..---.......---.....",
        ".........f..........",
        "......----..........",
        ".............m......",
        ".S........^^^....y..",
        "####################",
    ]),
    ("La casa del gato", [
        "....................",
        "....................",
        ".f.......ff.......f.",
        ".--.....BBBB.....--.",
        "....................",
        "....--........--....",
        "....................",
        ".f....m......m....f.",
        ".BB..BBBB..BBBB..BB.",
        "....................",
        ".S..y..^^^^^^...y.D.",
        "####################",
    ]),
    ("Tejados al atardecer", [
        "....................",
        "....................",
        "....................",
        "....................",
        ".....f.......f......",
        "....---.....---.....",
        "................f...",
        "........f......BBBB.",
        ".......BBB...f......",
        "..BBB......m........",
        ".S...^^^^^^BBBB^^^D.",
        "####################",
    ]),
    ("El pozo de ovillos", [
        "....................",
        "....................",
        "..f.......ff......f.",
        ".---....BBBB....---.",
        "....................",
        "....................",
        ".....y..f...y.......",
        "....---...---.......",
        "....................",
        "....................",
        ".S.y.^^^^^^^^^.y..D.",
        "####################",
    ]),
    ("La ratonera", [
        "....................",
        "....................",
        "....................",
        ".f.....m......m...f.",
        ".BBBBBBBBB..BBBBBBB.",
        "....................",
        "..........--........",
        "..f..m.........m..f.",
        "##########..########",
        "....................",
        ".S..f.m...y...m...D.",
        "####################",
    ]),
    ("Laberinto de ladrillos", [
        "....................",
        "....................",
        "....................",
        "....................",
        ".D....f.....f....f..",
        "BBBBBBBBBB---BBBB...",
        "....................",
        "..f.....m.......f...",
        "...---BBBBBBBBBBBBBB",
        "....................",
        ".S.....f...m...^^^..",
        "####################",
    ]),
    ("El gran final", [
        "....................",
        "....................",
        ".f.......ff.......f.",
        "---.....BBBB.....---",
        "....................",
        ".....m........m.....",
        "...BBBBB....BBBBB...",
        "..........f.........",
        "..f......---....f...",
        ".---...........---..",
        ".S..^^^.y..y..^^^.D.",
        "####################",
    ]),
]

# cielo arriba, cielo abajo, colinas lejanas, colinas cercanas, ambiente (también elige la música)
SKIES = [
    ((110, 196, 255), (206, 238, 255), (120, 200, 120), (90, 170, 100), "dia"),
    ((140, 186, 255), (255, 222, 204), (150, 190, 130), (110, 160, 110), "dia"),
    ((96, 176, 250), (190, 230, 255), (110, 180, 140), (80, 150, 120), "dia"),
    ((246, 140, 120), (255, 214, 150), (190, 110, 120), (150, 80, 110), "atardecer"),
    ((26, 28, 70), (84, 62, 124), (56, 50, 100), (40, 36, 80), "noche"),
    ((236, 120, 140), (255, 200, 140), (170, 100, 130), (130, 70, 110), "atardecer"),
    ((150, 200, 255), (255, 226, 240), (170, 200, 230), (130, 170, 210), "dia"),
    ((120, 190, 230), (220, 240, 200), (120, 170, 100), (90, 140, 80), "dia"),
    ((70, 50, 110), (200, 110, 140), (90, 60, 120), (60, 40, 90), "atardecer"),
    ((14, 16, 46), (60, 40, 100), (40, 34, 80), (26, 22, 60), "noche"),
]

# Canciones chiptune generadas por código: progresión (semitonos desde la tónica, calidad)
SONGS = {
    "menu": dict(bpm=104, root=60, seed=11, drums=False,
                 prog=[(0, "M"), (9, "m"), (5, "M"), (7, "M")]),
    "dia": dict(bpm=140, root=62, seed=4, drums=True,
                prog=[(0, "M"), (5, "M"), (9, "m"), (7, "M")]),
    "atardecer": dict(bpm=122, root=57, seed=21, drums=True,
                      prog=[(0, "m"), (8, "M"), (3, "M"), (10, "M")]),
    "noche": dict(bpm=96, root=55, seed=8, drums=True,
                  prog=[(0, "m"), (5, "m"), (8, "M"), (7, "M")]),
}

# ---------------------------------------------------------------------------
# Sprites en pixel art (16 x 16, mirando a la derecha)
# o contorno  b pelaje  d rayas  w blanco  e ojos  p rosa
# ---------------------------------------------------------------------------
CAT_TOP = [
    "................",
    "................",
    ".........o....o.",
    "........opo..opo",
    ".o......obbdbbbo",
    "obo.....obbebbeo",
    "obo.....obbebbeo",
    "obo.....obbwpwbo",
    ".booooooobbwwwbo",
    ".obbdbbdbbbbbbo.",
    ".obbdbbdbbbwwbo.",
    ".obbbbbbbbbbbbo.",
    "..obwwwwwwwwbo..",
]
LEGS = {
    "idle": [".obbo.....obbo..", ".obbo.....obbo..", ".oooo.....oooo.."],
    "run1": [".obbo......obbo.", "obbo........obbo", "ooo..........ooo"],
    "run2": ["..obbo...obbo...", "...obbo.obbo....", "...ooo..ooo....."],
    "jump": [".obbo......obbo.", "obo..........obo", "oo............oo"],
}

MOUSE = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "...........oo...",
    "....ooooo.oppo..",
    "...oggggggoggo..",
    "..ogggggggggeo..",
    "o.ogggggggggggpo",
    ".oogggggggggggo.",
]
MOUSE_FEET = ["....oo.....oo...", "...oo.......oo.."]

FISH = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "....ooooo...oo..",
    "..oobbbbboo.obo.",
    ".obebbbbbbbbobo.",
    ".obbbbbbbbbbobo.",
    "..oollllllloobo.",
    "....ooooo...oo..",
    "................",
    "................",
    "................",
    "................",
    "................",
]

CAT_COLORS = [
    dict(name="Naranjita", b=(240, 160, 64), d=(196, 106, 32), o=(58, 30, 26),
         e=(30, 26, 40), w=(255, 246, 234), p=(255, 143, 168), mark=(255, 80, 80)),
    dict(name="Nube", b=(172, 180, 198), d=(112, 120, 142), o=(38, 38, 56),
         e=(30, 60, 100), w=(250, 250, 255), p=(255, 143, 168), mark=(80, 160, 255)),
    dict(name="Sombra", b=(60, 54, 76), d=(38, 34, 50), o=(14, 10, 22),
         e=(170, 236, 90), w=(104, 96, 120), p=(255, 143, 168), mark=(110, 230, 110)),
    dict(name="Copito", b=(248, 242, 234), d=(216, 200, 188), o=(74, 62, 72),
         e=(60, 120, 210), w=(255, 255, 255), p=(255, 143, 168), mark=(255, 220, 60)),
]

KEYMAPS = [
    (pygame.K_a, pygame.K_d, pygame.K_w),
    (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP),
    (pygame.K_j, pygame.K_l, pygame.K_i),
    (pygame.K_KP4, pygame.K_KP6, pygame.K_KP8),
]
KEY_NAMES = ["A / D  +  W", "Flechas  +  Arriba", "J / L  +  I", "Num 4 / 6  +  Num 8"]


def make_sprite(rows, colors, size=(16, 16)):
    surf = pygame.Surface(size, pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != "." and ch in colors:
                surf.set_at((x, y), colors[ch])
    return surf


def build_cat_frames(colors):
    frames = {}
    for name, legs in LEGS.items():
        frames[name] = make_sprite(CAT_TOP + legs, colors)
    blink = [r.replace("e", "b") if i == 5 else r for i, r in enumerate(CAT_TOP)]
    frames["blink"] = make_sprite(blink + LEGS["idle"], colors)
    return {k: (v, pygame.transform.flip(v, True, False)) for k, v in frames.items()}


# ---------------------------------------------------------------------------
# Sonido sintetizado (sin archivos externos)
# ---------------------------------------------------------------------------
def config_path():
    base = os.environ.get("GATITOS_CONFIG_DIR") or os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "GatitosSaltarines", "config.json")


def load_settings():
    s = {"music": 6, "sfx": 8, "muted": False, "unlocked": 1}
    try:
        with open(config_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        for k in s:
            if k in data and type(data[k]) is type(s[k]):
                s[k] = data[k]
    except Exception:
        pass
    s["music"] = max(0, min(10, s["music"]))
    s["sfx"] = max(0, min(10, s["sfx"]))
    s["unlocked"] = max(1, min(len(LEVELS), s["unlocked"]))
    return s


def save_settings(s):
    try:
        path = config_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(s, f)
    except Exception:
        pass


def midi_freq(n):
    return 440.0 * 2 ** ((n - 69) / 12)


class Sounds:
    """Efectos y música chiptune sintetizados al vuelo (sin archivos externos)."""

    def __init__(self, settings):
        self.ok = False
        self.s = {}
        self.music = {}
        self.settings = settings
        self.current = None
        self.wanted = None
        self.paused = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self.rate, _, self.channels = pygame.mixer.get_init()
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(1)
            self.music_ch = pygame.mixer.Channel(0)
            self.ok = True
        except Exception:
            return
        self.s["jump"] = self.synth([(380, 720, 0.11)], "square", 0.18)
        self.s["fish"] = self.synth([(900, 900, 0.05), (1350, 1350, 0.09)], "square", 0.16)
        self.s["stomp"] = self.synth([(500, 120, 0.14)], "square", 0.22)
        self.s["hurt"] = self.synth([(600, 90, 0.35)], "saw", 0.22)
        self.s["boing"] = self.synth([(200, 900, 0.22)], "sine", 0.35)
        self.s["meow"] = self.synth([(520, 880, 0.12), (880, 620, 0.22)], "meow", 0.30)
        self.s["door"] = self.synth([(523, 523, 0.08), (659, 659, 0.08), (784, 784, 0.14)], "square", 0.16)
        self.s["clear"] = self.synth([(523, 523, 0.1), (659, 659, 0.1), (784, 784, 0.1),
                                      (1046, 1046, 0.3)], "square", 0.18)
        self.s["select"] = self.synth([(660, 660, 0.05)], "square", 0.15)
        # la música se compone en segundo plano para que el juego abra al instante
        threading.Thread(target=self._build_music, daemon=True).start()

    # -- efectos ---------------------------------------------------------------
    def synth(self, segments, wave, vol):
        buf = array.array("h")
        phase = 0.0
        for f0, f1, dur in segments:
            n = int(self.rate * dur)
            for i in range(n):
                t = i / max(1, n - 1)
                f = f0 + (f1 - f0) * t
                if wave == "meow":
                    f *= 1 + 0.03 * math.sin(i * 0.004)
                phase += f / self.rate
                ph = phase % 1.0
                if wave == "square":
                    v = 1.0 if ph < 0.5 else -1.0
                elif wave == "saw":
                    v = 2 * ph - 1
                elif wave == "meow":
                    v = 0.6 * math.sin(2 * math.pi * ph) + 0.4 * (2 * ph - 1)
                else:
                    v = math.sin(2 * math.pi * ph)
                env = min(1.0, i / 120) * (1 - t) ** 0.6
                s = int(v * env * vol * 32767)
                for _ in range(self.channels):
                    buf.append(s)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def play(self, name):
        if self.ok and name in self.s and not self.settings["muted"] and self.settings["sfx"] > 0:
            snd = self.s[name]
            snd.set_volume(self.settings["sfx"] / 10)
            snd.play()

    # -- música ----------------------------------------------------------------
    def _build_music(self):
        order = ["menu", "dia", "atardecer", "noche"]
        try:
            for name in order:
                self.music[name] = self.compose(SONGS[name])
        except Exception:
            pass

    def compose(self, song):
        rnd = random.Random(song["seed"])
        rate = self.rate
        step = 60.0 / song["bpm"] / 2  # corcheas
        spb = 8  # pasos por compás
        bars = 8
        prog = song["prog"] * 2
        nsteps = bars * spb
        step_len = int(rate * step)
        total = nsteps * step_len
        mix = [0.0] * total
        root = song["root"]
        scale_major = [0, 2, 4, 7, 9]
        scale_minor = [0, 3, 5, 7, 10]

        def add_note(start, length, freq, wave, vol, duty=0.5):
            n0 = start * step_len
            n = int(length * step_len)
            if n0 + n > total:
                n = total - n0
            inc = freq / rate
            ph = 0.0
            att = int(rate * 0.004)
            rel = max(1, int(n * 0.25))
            for i in range(n):
                ph += inc
                p = ph - int(ph)
                if wave == "sq":
                    v = 1.0 if p < duty else -1.0
                else:  # triángulo
                    v = 4.0 * abs(p - 0.5) - 1.0
                if i < att:
                    e = i / att
                elif i > n - rel:
                    e = (n - i) / rel
                else:
                    e = 1.0 - 0.3 * (i / n)
                mix[n0 + i] += v * e * vol

        def add_drum(start, kind):
            n0 = start * step_len
            if kind == "kick":
                n = int(rate * 0.12)
                ph = 0.0
                for i in range(min(n, total - n0)):
                    f = 140 - 100 * (i / n)
                    ph += f / rate
                    mix[n0 + i] += math.sin(6.2832 * ph) * (1 - i / n) * 0.55
            else:
                n = int(rate * (0.03 if kind == "hat" else 0.09))
                vol = 0.10 if kind == "hat" else 0.22
                r = random.Random(start)
                for i in range(min(n, total - n0)):
                    mix[n0 + i] += (r.random() * 2 - 1) * (1 - i / n) ** 2 * vol

        # melodía: 4 compases A + variación, repetidos con final distinto
        def melody_bars(bar_list, seed_shift):
            r = random.Random(song["seed"] * 31 + seed_shift)
            mel = []
            prev = 0
            for b in bar_list:
                off, q = prog[b]
                scale = scale_major if q == "M" else scale_minor
                chord = [0, 4 if q == "M" else 3, 7]
                s = 0
                while s < spb:
                    if r.random() < 0.18 and s % 2 == 1:
                        s += 1
                        continue
                    length = r.choice([1, 1, 2, 2, 3]) if s < spb - 1 else 1
                    length = min(length, spb - s)
                    if s % 4 == 0:
                        deg = r.choice(chord)
                    else:
                        cand = [x for x in scale + [12, 14] if abs(x - prev) <= 5] or scale
                        deg = r.choice(cand)
                    prev = deg
                    mel.append((b * spb + s, length, root + 12 + off + deg))
                    s += length
            return mel

        motif = melody_bars([0, 1, 2, 3], 0)
        ending = melody_bars([6, 7], 1)
        notes = motif + [(st + 4 * spb, ln, nt) for st, ln, nt in motif if st < 2 * spb] + ending
        for st, ln, nt in notes:
            add_note(st, ln * 0.9, midi_freq(nt), "sq", 0.11, 0.25)

        for b in range(bars):
            off, q = prog[b]
            third = 4 if q == "M" else 3
            # bajo
            for s in range(spb):
                n = root - 24 + off + (7 if s % 4 == 2 else 0)
                add_note(b * spb + s, 0.8, midi_freq(n), "tri", 0.22)
            # arpegio suave
            arp = [0, third, 7, 12, 7, third, 0, third]
            for s in range(spb):
                add_note(b * spb + s, 0.5, midi_freq(root + off + arp[s]), "sq", 0.035, 0.125)
            if song["drums"]:
                for s in range(spb):
                    if s in (0, 4) or (b % 2 == 1 and s == 7):
                        add_drum(b * spb + s, "kick")
                    if s in (2, 6):
                        add_drum(b * spb + s, "snare")
                    if s % 2 == 1:
                        add_drum(b * spb + s, "hat")

        buf = array.array("h")
        ch = self.channels
        for v in mix:
            v = 1.0 if v > 1.0 else (-1.0 if v < -1.0 else v)
            s = int(v * 26000)
            for _ in range(ch):
                buf.append(s)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def music_volume(self):
        if self.settings["muted"]:
            return 0.0
        return self.settings["music"] / 10

    def set_track(self, name):
        self.wanted = name

    def set_paused(self, paused):
        self.paused = paused

    def update(self):
        """Se llama cada frame: arranca la pista pedida cuando ya está lista y aplica el volumen."""
        if not self.ok:
            return
        if self.wanted != self.current and self.wanted in self.music:
            self.music_ch.stop()
            self.music_ch.play(self.music[self.wanted], loops=-1, fade_ms=600)
            self.current = self.wanted
        vol = self.music_volume() * (0.35 if self.paused else 1.0)
        self.music_ch.set_volume(vol)


# ---------------------------------------------------------------------------
# Tiles prerenderizados
# ---------------------------------------------------------------------------
def build_tiles():
    rnd = random.Random(7)
    t = {}
    dirt = pygame.Surface((TILE, TILE))
    dirt.fill((138, 90, 60))
    for _ in range(14):
        c = rnd.choice([(110, 70, 48), (160, 108, 72), (120, 78, 52)])
        x, y = rnd.randrange(16), rnd.randrange(16)
        dirt.fill(c, (x, y, 2, 1))
    t["dirt"] = dirt
    grass = dirt.copy()
    grass.fill((92, 192, 74), (0, 0, 16, 4))
    grass.fill((142, 224, 112), (0, 0, 16, 1))
    for x in range(16):
        if (x * 7) % 3 == 0:
            grass.set_at((x, 4), (62, 154, 58))
        else:
            grass.set_at((x, 4), (92, 192, 74))
            grass.set_at((x, 5), (62, 154, 58))
    t["grass"] = grass

    brick = pygame.Surface((TILE, TILE))
    brick.fill((93, 94, 120))
    for row in range(4):
        off = 0 if row % 2 == 0 else -4
        for col in range(-1, 3):
            r = pygame.Rect(col * 8 + off + 1, row * 4 + 1, 7, 3)
            brick.fill((142, 143, 168), r)
            brick.fill((180, 181, 204), (r.x, r.y, r.w, 1))
    t["brick"] = brick

    plat = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    plat.fill((192, 136, 80), (0, 0, 16, 5))
    plat.fill((226, 172, 112), (0, 0, 16, 1))
    plat.fill((122, 80, 48), (0, 5, 16, 1))
    plat.fill((122, 80, 48), (7, 2, 1, 3))
    plat.fill((150, 100, 60), (2, 6, 2, 3))
    plat.fill((150, 100, 60), (12, 6, 2, 3))
    t["plat"] = plat

    spike = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    for sx in (0, 8):
        pygame.draw.polygon(spike, (80, 88, 106), [(sx, 15), (sx + 4, 6), (sx + 7, 15)])
        pygame.draw.polygon(spike, (214, 222, 232), [(sx + 1, 15), (sx + 4, 8), (sx + 6, 15)])
        spike.set_at((sx + 4, 7), (255, 255, 255))
    t["spike"] = spike
    return t


def draw_yarn(surf, x, y, squash):
    h = 12 - squash
    rect = pygame.Rect(x + 2, y + 16 - h, 12, h)
    pygame.draw.ellipse(surf, (150, 40, 90), rect.inflate(2, 2))
    pygame.draw.ellipse(surf, (240, 100, 160), rect)
    pygame.draw.arc(surf, (255, 170, 210), rect.inflate(-4, -2), 0.5, 2.6)
    pygame.draw.line(surf, (190, 60, 120), (rect.x + 3, rect.y + 2), (rect.right - 3, rect.bottom - 3))
    pygame.draw.line(surf, (190, 60, 120), (rect.x + 2, rect.centery), (rect.centerx, rect.bottom - 2))
    pygame.draw.line(surf, (240, 100, 160), (rect.right - 1, rect.bottom - 2), (rect.right + 2, rect.bottom))


def draw_door(surf, rect, open_amt, t):
    x, y = rect.x, rect.y
    pygame.draw.rect(surf, (70, 44, 34), (x - 1, y + 2, 18, 30))
    pygame.draw.rect(surf, (70, 44, 34), (x + 1, y, 14, 3))
    inner = pygame.Rect(x + 1, y + 3, 14, 29)
    pygame.draw.rect(surf, (32, 20, 42), inner)
    if open_amt > 0:
        glow = 160 + int(40 * math.sin(t * 0.1))
        pygame.draw.rect(surf, (255, glow, 90), (inner.x + 2, inner.bottom - 6, inner.w - 4, 5))
        pygame.draw.rect(surf, (255, 230, 150), (inner.x + 4, inner.bottom - 4, inner.w - 8, 2))
    w = int(inner.w * (1 - open_amt))
    if w > 0:
        door = pygame.Rect(inner.x, inner.y, w, inner.h)
        pygame.draw.rect(surf, (166, 104, 62), door)
        for px in range(door.x + 4, door.right, 4):
            pygame.draw.line(surf, (128, 78, 46), (px, door.y), (px, door.bottom - 1))
        if w > 8:
            pygame.draw.rect(surf, (128, 78, 46), (door.x + 3, door.bottom - 9, 8, 7))
            pygame.draw.rect(surf, (90, 54, 34), (door.x + 4, door.bottom - 8, 6, 5))
            surf.set_at((door.right - 3, door.y + 15), (255, 220, 80))
    # cartel con huellita
    sign = pygame.Rect(x + 3, y - 9, 10, 8)
    pygame.draw.rect(surf, (90, 54, 34), sign.inflate(2, 2))
    pygame.draw.rect(surf, (214, 168, 110), sign)
    paw = (255, 143, 168) if open_amt > 0 else (130, 90, 60)
    surf.fill(paw, (x + 6, y - 5, 4, 3))
    for dx in (5, 7, 9, 11):
        if dx in (5, 11):
            surf.set_at((x + dx, y - 6), paw)
        else:
            surf.set_at((x + dx, y - 8), paw)


HEART = [".o.o.", "ooooo", "ooooo", ".ooo.", "..o.."]


# ---------------------------------------------------------------------------
# Entidades
# ---------------------------------------------------------------------------
class Level:
    def __init__(self, idx):
        self.idx = idx
        self.name, rows = LEVELS[idx]
        self.grid = [["." for _ in range(COLS)] for _ in range(ROWS)]
        self.spikes, self.fish, self.yarns, self.mice = [], [], [], []
        self.door = pygame.Rect(0, 0, 16, 32)
        self.spawn = (16, 160)
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                x, y = c * TILE, r * TILE
                if ch in "#B-":
                    self.grid[r][c] = ch
                elif ch == "^":
                    self.spikes.append(pygame.Rect(x + 2, y + 9, 12, 7))
                elif ch == "f":
                    self.fish.append([x, y, True, random.random() * 6])
                elif ch == "y":
                    self.yarns.append([x, y, 0])
                elif ch == "m":
                    self.mice.append(Mouse(x + 2, y + 9))
                elif ch == "D":
                    self.door = pygame.Rect(x, y - TILE, 16, 32)
                elif ch == "S":
                    self.spawn = (x + 2, y + 4)
        self.total_fish = len(self.fish)
        self.door_open = 0.0

    def tile(self, c, r):
        if c < 0 or c >= COLS:
            return "#"
        if r < 0:
            return "."
        if r >= ROWS:
            return "#"
        return self.grid[r][c]

    def solid(self, c, r):
        return self.tile(c, r) in "#B"

    def fish_left(self):
        return sum(1 for f in self.fish if f[2])


class Mouse:
    def __init__(self, x, y):
        self.x, self.y = float(x), float(y)
        self.w, self.h = 12, 7
        self.vx = random.choice([-0.55, 0.55])
        self.vy = 0.0
        self.alive = True
        self.squish = 0
        self.anim = 0

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    def update(self, lvl):
        if not self.alive:
            self.squish += 1
            return
        self.anim += 1
        self.vy = min(MAX_FALL, self.vy + GRAVITY)
        self.y += self.vy
        r = int((self.y + self.h) // TILE)
        for c in (int(self.x // TILE), int((self.x + self.w - 0.01) // TILE)):
            if lvl.tile(c, r) in "#B-" and self.vy > 0:
                self.y = r * TILE - self.h
                self.vy = 0
        self.x += self.vx
        front = self.x + self.w + 1 if self.vx > 0 else self.x - 1
        fc = int(front // TILE)
        if lvl.solid(fc, int((self.y + self.h / 2) // TILE)):
            self.vx = -self.vx
            self.x += self.vx * 2
        elif self.vy == 0 and lvl.tile(fc, int((self.y + self.h + 2) // TILE)) not in "#B-":
            self.vx = -self.vx
            self.x += self.vx * 2


class Cat:
    def __init__(self, idx, frames):
        self.idx = idx
        self.colors = CAT_COLORS[idx]
        self.frames = frames
        self.w, self.h = 12, 12
        self.score = 0
        self.reset((16, 160))

    def reset(self, spawn):
        self.spawn = spawn
        self.x = float(spawn[0] + self.idx * 6)
        self.y = float(spawn[1])
        self.vx = self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.state = "alive"  # alive / dead / entered
        self.timer = 0
        self.invuln = 60
        self.coyote = 0
        self.jbuf = 0
        self.anim = 0
        self.squash = 0
        self.standing_on = None
        self.last_dx = 0.0
        self.prev_bottom = self.y + self.h

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    def active(self):
        return self.state == "alive"

    def hurt(self, game):
        if self.invuln > 0 or self.state != "alive":
            return
        self.state = "dead"
        self.timer = 50
        self.score = max(0, self.score - 1)
        game.burst(self.x + 6, self.y + 6, self.colors["b"], 14)
        game.burst(self.x + 6, self.y + 6, (255, 255, 255), 8)
        game.sounds.play("hurt")
        game.shake = 6

    def update(self, game, inp):
        lvl = game.level
        if self.invuln > 0:
            self.invuln -= 1
        if self.state == "entered":
            return
        if self.state == "dead":
            self.timer -= 1
            if self.timer <= 0:
                self.x, self.y = float(self.spawn[0]), float(self.spawn[1])
                self.vx = self.vy = 0.0
                self.state = "alive"
                self.invuln = 90
                game.burst(self.x + 6, self.y + 6, (255, 255, 255), 10)
            return

        left, right, jheld, jpress = inp
        move = (1 if right else 0) - (1 if left else 0)
        if move:
            self.facing = move
        accel = 0.25 if self.on_ground else 0.15
        self.vx += (move * RUN_SPEED - self.vx) * accel
        if abs(self.vx) < 0.05:
            self.vx = 0.0

        self.jbuf = 7 if jpress else max(0, self.jbuf - 1)
        self.coyote = 6 if self.on_ground else max(0, self.coyote - 1)
        if self.jbuf and self.coyote:
            self.vy = JUMP_VEL
            self.jbuf = self.coyote = 0
            self.on_ground = False
            game.sounds.play("jump")
            game.dust(self.x + 6, self.y + self.h)
        if not jheld and self.vy < -2.0:
            self.vy += 0.45
        self.vy = min(MAX_FALL, self.vy + GRAVITY)

        # llevado encima de otro gatito
        carry = 0.0
        if self.standing_on is not None and self.standing_on.active():
            carry = self.standing_on.last_dx

        old_x = self.x
        self.prev_bottom = self.y + self.h
        self.move_x(lvl, self.vx + carry)
        was_ground = self.on_ground
        self.on_ground = False
        prev_on = self.standing_on
        self.standing_on = None
        self.move_y(lvl, self.vy, game)
        self.last_dx = self.x - old_x
        if self.on_ground and not was_ground:
            self.squash = 6
            if self.standing_on is not None and prev_on is not self.standing_on:
                game.hearts.append([self.x + 4, self.y - 6, 50])
        if self.squash:
            self.squash -= 1
        if abs(self.vx) > 0.3 and self.on_ground:
            self.anim += 1
        else:
            self.anim = 0

        # interacciones
        r = self.rect()
        for s in lvl.spikes:
            if r.colliderect(s):
                self.hurt(game)
                return
        for f in lvl.fish:
            if f[2] and r.colliderect(pygame.Rect(f[0] + 2, f[1] + 5, 12, 6)):
                f[2] = False
                self.score += 1
                game.burst(f[0] + 8, f[1] + 8, (255, 146, 84), 10)
                game.burst(f[0] + 8, f[1] + 8, (255, 240, 120), 6)
                game.sounds.play("fish")
                if lvl.fish_left() == 0:
                    game.sounds.play("door")
        for yv in lvl.yarns:
            yr = pygame.Rect(yv[0] + 2, yv[1] + 6, 12, 10)
            if self.vy > 0 and r.colliderect(yr) and self.prev_bottom <= yr.y + 6:
                self.y = yr.y - self.h
                self.vy = YARN_VEL
                yv[2] = 8
                game.sounds.play("boing")
                game.burst(yv[0] + 8, yv[1] + 6, (240, 100, 160), 6)
        for m in lvl.mice:
            if m.alive and r.colliderect(m.rect()):
                if self.vy > 0 and self.prev_bottom <= m.y + 5:
                    m.alive = False
                    self.vy = -4.6
                    self.score += 2
                    game.sounds.play("stomp")
                    game.burst(m.x + 6, m.y + 4, (190, 190, 200), 10)
                    game.shake = 3
                else:
                    self.hurt(game)
                    return
        if lvl.door_open >= 1 and r.colliderect(lvl.door.inflate(-6, -10)):
            self.state = "entered"
            game.burst(lvl.door.centerx, lvl.door.bottom - 8, (255, 220, 120), 14)
            game.sounds.play("meow")

    def move_x(self, lvl, dx):
        self.x += dx
        top = int(self.y // TILE)
        bot = int((self.y + self.h - 0.01) // TILE)
        if dx > 0:
            c = int((self.x + self.w - 0.01) // TILE)
            if any(lvl.solid(c, r) for r in range(top, bot + 1)):
                self.x = c * TILE - self.w
                self.vx = 0
        elif dx < 0:
            c = int(self.x // TILE)
            if any(lvl.solid(c, r) for r in range(top, bot + 1)):
                self.x = (c + 1) * TILE
                self.vx = 0

    def move_y(self, lvl, dy, game):
        self.y += dy
        left = int(self.x // TILE)
        right = int((self.x + self.w - 0.01) // TILE)
        if dy > 0:
            r = int((self.y + self.h - 0.01) // TILE)
            for c in range(left, right + 1):
                t = lvl.tile(c, r)
                if t in "#B" or (t == "-" and self.prev_bottom <= r * TILE + 0.01):
                    self.y = r * TILE - self.h
                    self.vy = 0
                    self.on_ground = True
                    return
            # aterrizar sobre otro gatito
            for o in game.cats:
                if o is self or not o.active():
                    continue
                if self.x < o.x + o.w - 2 and self.x + self.w > o.x + 2:
                    if self.prev_bottom <= o.y + 3 and self.y + self.h >= o.y:
                        self.y = o.y - self.h
                        self.vy = 0
                        self.on_ground = True
                        self.standing_on = o
                        return
        elif dy < 0:
            r = int(self.y // TILE)
            for c in range(left, right + 1):
                if lvl.solid(c, r):
                    self.y = (r + 1) * TILE
                    self.vy = 0
                    return

    def draw(self, surf, tick):
        if self.state != "alive":
            return
        if self.invuln > 0 and (self.invuln // 4) % 2 == 0 and self.invuln < 85:
            return
        if not self.on_ground:
            name = "jump"
        elif self.anim > 0:
            name = ["run1", "idle", "run2", "idle"][(self.anim // 5) % 4]
        else:
            name = "blink" if (tick + self.idx * 47) % 200 < 8 else "idle"
        img = self.frames[name][0 if self.facing > 0 else 1]
        bx = int(self.x) - 2
        by = int(self.y + self.h) - 16
        if self.squash:
            img = pygame.transform.scale(img, (18, 14))
            surf.blit(img, (bx - 1, by + 2))
        else:
            surf.blit(img, (bx, by))
        # marcador de jugador
        mx, my = int(self.x) + 6, by - 1
        bob = int(math.sin(tick * 0.12 + self.idx) * 1.2)
        col = self.colors["mark"]
        pygame.draw.polygon(surf, (20, 16, 30), [(mx - 3, my - 5 + bob), (mx + 3, my - 5 + bob), (mx, my - 1 + bob)])
        pygame.draw.polygon(surf, col, [(mx - 2, my - 5 + bob), (mx + 2, my - 5 + bob), (mx, my - 2 + bob)])


# ---------------------------------------------------------------------------
# Juego
# ---------------------------------------------------------------------------
class Game:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Gatitos Saltarines")
        self.cat_frames = [build_cat_frames(c) for c in CAT_COLORS]
        icon = pygame.transform.scale(self.cat_frames[0]["idle"][0], (64, 64))
        pygame.display.set_icon(icon)
        try:
            self.screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE, vsync=1)
        except Exception:
            self.screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
        self.canvas = pygame.Surface((W, H))
        self.clock = pygame.time.Clock()
        self.settings = load_settings()
        self.sounds = Sounds(self.settings)
        self.sounds.set_track("menu")
        self.menu_sel = 0
        self.pause_sel = 0
        self.start_level = self.settings["unlocked"] - 1
        self.toast = ("", 0)
        self.tiles = build_tiles()
        self.mouse_img = [make_sprite(MOUSE + [f], {"o": (40, 30, 40), "g": (150, 150, 166),
                                                     "e": (20, 10, 20), "p": (255, 150, 170)})
                          for f in MOUSE_FEET]
        self.fish_img = make_sprite(FISH, {"o": (110, 36, 30), "b": (255, 146, 84),
                                           "l": (255, 222, 180), "e": (10, 10, 20)})
        self.heart_img = make_sprite(HEART, {"o": (255, 90, 130)}, (5, 5))
        self.font_s = pygame.font.Font(None, 14)
        self.font_m = pygame.font.Font(None, 20)
        self.font_l = pygame.font.Font(None, 34)
        self.joys = []
        self.refresh_joysticks()
        self.num_players = 2
        self.state = "menu"
        self.tick = 0
        self.particles = []
        self.hearts = []
        self.shake = 0
        self.prev_jump = [False] * 4
        self.clouds = [[random.uniform(0, W), random.uniform(10, 80), random.uniform(0.05, 0.2),
                        random.randint(6, 12)] for _ in range(6)]
        self.stars = [(random.randrange(W), random.randrange(120), random.random() * 6) for _ in range(40)]
        self.menu_cats = [[-20 - i * 26, i] for i in range(4)]
        self.level_idx = 0
        self.level = None
        self.cats = []
        self.bg_cache = {}

    def refresh_joysticks(self):
        self.joys = []
        for i in range(pygame.joystick.get_count()):
            try:
                j = pygame.joystick.Joystick(i)
                j.init()
                self.joys.append(j)
            except Exception:
                pass

    # -- partida -----------------------------------------------------------
    def start_game(self, level=0):
        self.cats = [Cat(i, self.cat_frames[i]) for i in range(self.num_players)]
        self.load_level(level)

    def load_level(self, idx):
        self.level_idx = idx
        self.level = Level(idx)
        for c in self.cats:
            c.reset(self.level.spawn)
        self.particles.clear()
        self.hearts.clear()
        self.state = "play"
        self.intro = 120
        self.sounds.set_track(SKIES[idx][4])
        self.sounds.set_paused(False)

    # -- input ---------------------------------------------------------------
    def read_input(self, keys):
        res = []
        for i in range(self.num_players):
            kl, kr, kj = KEYMAPS[i]
            left, right, jump = keys[kl], keys[kr], keys[kj]
            if i < len(self.joys):
                j = self.joys[i]
                try:
                    ax = j.get_axis(0) if j.get_numaxes() > 0 else 0
                    hx = j.get_hat(0)[0] if j.get_numhats() > 0 else 0
                    left = left or ax < -0.4 or hx < 0
                    right = right or ax > 0.4 or hx > 0
                    for b in range(min(2, j.get_numbuttons())):
                        jump = jump or j.get_button(b)
                except Exception:
                    pass
            press = jump and not self.prev_jump[i]
            self.prev_jump[i] = bool(jump)
            res.append((left, right, jump, press))
        return res

    # -- efectos -------------------------------------------------------------
    def burst(self, x, y, color, n):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(0.5, 2.2)
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s - 0.8, random.randint(18, 34), color])

    def dust(self, x, y):
        for _ in range(5):
            self.particles.append([x + random.uniform(-4, 4), y - 1, random.uniform(-0.6, 0.6),
                                   random.uniform(-0.6, -0.1), random.randint(10, 18), (230, 220, 200)])

    # -- actualización -------------------------------------------------------
    def update(self, keys):
        self.tick += 1
        for cl in self.clouds:
            cl[0] += cl[2]
            if cl[0] > W + 30:
                cl[0] = -30
        if self.state == "menu":
            for mc in self.menu_cats:
                mc[0] += 0.9
                if mc[0] > W + 20:
                    mc[0] = -20 - 3 * 26 + (mc[0] - W - 20)
            return
        if self.state in ("pause", "end"):
            return

        lvl = self.level
        if self.intro > 0:
            self.intro -= 1
        inputs = self.read_input(keys)
        for c, inp in zip(self.cats, inputs):
            c.update(self, inp)
        for m in lvl.mice:
            m.update(lvl)
        lvl.mice = [m for m in lvl.mice if m.alive or m.squish < 30]
        for yv in lvl.yarns:
            if yv[2]:
                yv[2] -= 1
        if lvl.fish_left() == 0 and lvl.door_open < 1:
            lvl.door_open = min(1.0, lvl.door_open + 0.04)

        for p in self.particles:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.08
            p[4] -= 1
        self.particles = [p for p in self.particles if p[4] > 0]
        for h in self.hearts:
            h[1] -= 0.4
            h[2] -= 1
        self.hearts = [h for h in self.hearts if h[2] > 0]
        if self.shake:
            self.shake -= 1

        if self.state == "play" and all(c.state == "entered" for c in self.cats):
            self.state = "clear"
            self.clear_timer = 150
            self.sounds.play("clear")
        elif self.state == "clear":
            self.clear_timer -= 1
            if self.tick % 6 == 0:
                self.burst(random.uniform(40, W - 40), random.uniform(30, 110),
                           random.choice([(255, 120, 160), (255, 220, 80), (120, 200, 255), (140, 230, 120)]), 8)
            if self.clear_timer <= 0:
                nxt = self.level_idx + 2
                if nxt <= len(LEVELS) and nxt > self.settings["unlocked"]:
                    self.settings["unlocked"] = nxt
                    self.start_level = nxt - 1
                    save_settings(self.settings)
                if self.level_idx + 1 < len(LEVELS):
                    self.load_level(self.level_idx + 1)
                else:
                    self.state = "end"
                    self.sounds.set_track("menu")
                    self.sounds.play("meow")

    # -- dibujo --------------------------------------------------------------
    def text(self, surf, msg, font, color, center=None, topleft=None, shadow=(20, 14, 30)):
        img = font.render(msg, False, color)
        rect = img.get_rect()
        if center:
            rect.center = center
        else:
            rect.topleft = topleft
        sh = font.render(msg, False, shadow)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1)):
            surf.blit(sh, rect.move(dx, dy))
        surf.blit(img, rect)
        return rect

    def background(self, idx):
        if idx not in self.bg_cache:
            top, bot, h1, h2, _ = SKIES[idx]
            bg = pygame.Surface((W, H))
            for y in range(H):
                t = y / H
                band = int(t * 12) / 12  # degradado en bandas, estilo pixel
                col = [int(top[k] + (bot[k] - top[k]) * band) for k in range(3)]
                pygame.draw.line(bg, col, (0, y), (W, y))
            for x in range(W):
                y1 = int(118 + 14 * math.sin(x * 0.025 + idx) + 6 * math.sin(x * 0.07))
                pygame.draw.line(bg, h1, (x, y1), (x, H))
            for x in range(W):
                y2 = int(146 + 10 * math.sin(x * 0.04 + 2 + idx) + 4 * math.sin(x * 0.11))
                pygame.draw.line(bg, h2, (x, y2), (x, H))
            self.bg_cache[idx] = bg
        return self.bg_cache[idx]

    def draw_sky_extras(self, surf, idx):
        kind = SKIES[idx][4]
        if kind == "noche":
            for sx, sy, ph in self.stars:
                if math.sin(self.tick * 0.05 + ph) > -0.3:
                    surf.set_at((sx, sy), (255, 255, 220))
            pygame.draw.circle(surf, (255, 248, 210), (262, 34), 12)
            pygame.draw.circle(surf, SKIES[idx][0], (268, 30), 10)
        else:
            if kind == "atardecer":
                pygame.draw.circle(surf, (255, 236, 160), (250, 120), 18)
            elif idx % 2 == 0:
                pygame.draw.circle(surf, (255, 244, 170), (276, 30), 11)
                pygame.draw.circle(surf, (255, 255, 220), (276, 30), 8)
            for cx, cy, _, r in self.clouds:
                col = (255, 255, 255) if kind != "atardecer" else (255, 226, 214)
                pygame.draw.circle(surf, col, (int(cx), int(cy)), r)
                pygame.draw.circle(surf, col, (int(cx) + r, int(cy) + 2), r - 2)
                pygame.draw.circle(surf, col, (int(cx) - r, int(cy) + 3), r - 3)
                pygame.draw.rect(surf, col, (int(cx) - r * 2 + 3, int(cy) + 2, r * 4 - 6, r - 2))

    def draw_level(self, surf):
        lvl = self.level
        surf.blit(self.background(lvl.idx), (0, 0))
        self.draw_sky_extras(surf, lvl.idx)
        for r in range(ROWS):
            for c in range(COLS):
                t = lvl.grid[r][c]
                x, y = c * TILE, r * TILE
                if t == "#":
                    surf.blit(self.tiles["dirt" if lvl.solid(c, r - 1) else "grass"], (x, y))
                elif t == "B":
                    surf.blit(self.tiles["brick"], (x, y))
                elif t == "-":
                    surf.blit(self.tiles["plat"], (x, y))
        for s in lvl.spikes:
            surf.blit(self.tiles["spike"], (s.x - 2, s.y - 9))
        draw_door(surf, lvl.door, lvl.door_open, self.tick)
        for yv in lvl.yarns:
            draw_yarn(surf, yv[0], yv[1], min(4, yv[2]))
        for f in lvl.fish:
            if f[2]:
                bob = int(math.sin(self.tick * 0.08 + f[3]) * 2)
                surf.blit(self.fish_img, (f[0], f[1] + bob))
                if (self.tick + int(f[3] * 10)) % 90 < 6:
                    surf.set_at((f[0] + 4, f[1] + 6 + bob), (255, 255, 255))
        for m in lvl.mice:
            img = self.mouse_img[(m.anim // 8) % 2]
            if m.vx < 0:
                img = pygame.transform.flip(img, True, False)
            bx, by = int(m.x) - 2, int(m.y + m.h) - 16
            if not m.alive:
                img = pygame.transform.scale(img, (16, 6))
                by += 10
                if m.squish > 20 and m.squish % 4 < 2:
                    continue
            surf.blit(img, (bx, by))
        for c in self.cats:
            c.draw(surf, self.tick)
        for p in self.particles:
            sz = 2 if p[4] > 12 else 1
            surf.fill(p[5], (int(p[0]), int(p[1]), sz, sz))
        for hx, hy, life in self.hearts:
            if life > 10 or life % 4 < 2:
                surf.blit(self.heart_img, (int(hx), int(hy)))

    def draw_hud(self, surf):
        lvl = self.level
        pygame.draw.rect(surf, (20, 14, 30), (0, 0, W, 13))
        pygame.draw.line(surf, (70, 56, 90), (0, 13), (W, 13))
        x = 3
        for c in self.cats:
            head = c.frames["idle"][0].subsurface((7, 2, 9, 8))
            surf.blit(head, (x, 3))
            col = c.colors["mark"]
            self.text(surf, str(c.score), self.font_s, col, topleft=(x + 11, 3))
            x += 34
        left = lvl.fish_left()
        surf.blit(self.fish_img, (W - 120, -3))
        msg = f"{lvl.total_fish - left}/{lvl.total_fish}" if left else "¡A la puerta!"
        self.text(surf, msg, self.font_s, (255, 240, 160) if not left else (220, 240, 255),
                  topleft=(W - 103, 3))
        self.text(surf, f"Nivel {lvl.idx + 1}", self.font_s, (255, 255, 255), topleft=(W - 42, 3))

    # -- menús ----------------------------------------------------------------
    MENU_ITEMS = ["players", "level", "music", "sfx", "play"]
    PAUSE_ITEMS = ["resume", "music", "sfx", "restart", "menu"]

    def draw_bar(self, surf, x, y, value, active):
        for i in range(10):
            on = i < value and not self.settings["muted"]
            col = (255, 220, 90) if on and active else ((230, 230, 240) if on else (70, 64, 90))
            surf.fill((20, 14, 30), (x + i * 6 - 1, y - 1, 6, 9))
            surf.fill(col, (x + i * 6, y, 4, 7))

    def draw_option_row(self, surf, y, label, value_text, selected, bar=None):
        col = (255, 230, 120) if selected else (235, 235, 250)
        if selected:
            arrow_x = 74 + int(math.sin(self.tick * 0.2) * 2)
            self.text(surf, ">", self.font_m, col, center=(arrow_x, y))
        self.text(surf, label, self.font_m, col, topleft=(84, y - 7))
        if bar is not None:
            self.draw_bar(surf, 168, y - 4, bar, selected)
            if self.settings["muted"]:
                self.text(surf, "silencio", self.font_s, (255, 140, 140), topleft=(230, y - 4))
        elif value_text:
            self.text(surf, value_text, self.font_m, col, topleft=(168, y - 7))

    def draw_menu(self, surf):
        surf.blit(self.background(0), (0, 0))
        self.draw_sky_extras(surf, 0)
        for c in range(COLS):
            surf.blit(self.tiles["grass"], (c * TILE, H - TILE))
        bob = int(math.sin(self.tick * 0.06) * 2)
        self.text(surf, "Gatitos", self.font_l, (255, 200, 90), center=(W // 2, 20 + bob), shadow=(70, 30, 30))
        self.text(surf, "Saltarines", self.font_l, (255, 150, 180), center=(W // 2, 42 + bob), shadow=(70, 30, 50))
        unlocked = self.settings["unlocked"]
        rows = [
            ("Jugadores", f"<  {self.num_players}  >", None),
            ("Nivel", f"<  {self.start_level + 1} / {unlocked}  >", None),
            ("Música", None, self.settings["music"]),
            ("Efectos", None, self.settings["sfx"]),
            ("¡A jugar!", "", None),
        ]
        for i, (label, val, bar) in enumerate(rows):
            self.draw_option_row(surf, 66 + i * 13, label, val, self.menu_sel == i, bar)
        # controles de los jugadores elegidos
        for i in range(self.num_players):
            x = 30 + (i % 2) * 140
            y = 131 + (i // 2) * 10
            surf.blit(self.cat_frames[i]["idle"][0].subsurface((7, 2, 9, 8)), (x, y))
            self.text(surf, f"J{i + 1}: {KEY_NAMES[i]}", self.font_s, CAT_COLORS[i]["mark"], topleft=(x + 12, y))
        self.text(surf, "Flechas: elegir y cambiar · ENTER jugar · M silencio",
                  self.font_s, (230, 236, 250), center=(W // 2, 156))
        for mx, i in self.menu_cats:
            name = ["run1", "idle", "run2", "idle"][(self.tick // 5 + i) % 4]
            surf.blit(self.cat_frames[i][name][0], (int(mx), H - TILE - 16))

    def draw_pause(self, surf):
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((10, 6, 20, 170))
        surf.blit(shade, (0, 0))
        self.text(surf, "Pausa", self.font_l, (255, 255, 255), center=(W // 2, 40))
        rows = [
            ("Continuar", "", None),
            ("Música", None, self.settings["music"]),
            ("Efectos", None, self.settings["sfx"]),
            ("Reiniciar nivel", "", None),
            ("Menú principal", "", None),
        ]
        for i, (label, val, bar) in enumerate(rows):
            self.draw_option_row(surf, 70 + i * 15, label, val, self.pause_sel == i, bar)
        self.text(surf, "ESC continuar · Izq/Der volumen · M silencio", self.font_s,
                  (210, 210, 240), center=(W // 2, 160))

    def draw(self):
        surf = self.canvas
        if self.state == "menu":
            self.draw_menu(surf)
        else:
            self.draw_level(surf)
            self.draw_hud(surf)
            if self.intro > 0 and self.state == "play":
                self.text(surf, f"Nivel {self.level.idx + 1}", self.font_m, (255, 255, 255), center=(W // 2, 60))
                self.text(surf, self.level.name, self.font_m, (255, 220, 120), center=(W // 2, 76))
            if self.state == "clear":
                self.text(surf, "¡Nivel completado!", self.font_l, (255, 230, 120), center=(W // 2, 80))
            elif self.state == "pause":
                self.draw_pause(surf)
            elif self.state == "end":
                self.draw_end(surf)
        msg, t = self.toast
        if t > 0:
            self.toast = (msg, t - 1)
            self.text(surf, msg, self.font_s, (255, 255, 255), center=(W // 2, H - 8))
        if self.shake:
            off = (random.randint(-2, 2), random.randint(-2, 2))
            self.screen.fill((0, 0, 0))
            self.screen.blit(surf, off)
        else:
            self.screen.blit(surf, (0, 0))
        pygame.display.flip()

    def draw_end(self, surf):
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((10, 6, 20, 170))
        surf.blit(shade, (0, 0))
        self.text(surf, "¡Los gatitos llegaron a casa!", self.font_m, (255, 220, 120), center=(W // 2, 30))
        ranking = sorted(self.cats, key=lambda c: -c.score)
        best = ranking[0].score
        n = len(ranking)
        for i, c in enumerate(ranking):
            x = W // 2 - (n - 1) * 30 + i * 60
            big = pygame.transform.scale(c.frames["idle"][0], (32, 32))
            surf.blit(big, (x - 16, 70))
            if c.score == best:
                pygame.draw.polygon(surf, (255, 210, 60), [(x - 8, 70), (x - 8, 62), (x - 4, 66), (x, 60),
                                                           (x + 4, 66), (x + 8, 62), (x + 8, 70)])
            self.text(surf, f"J{c.idx + 1}", self.font_s, c.colors["mark"], center=(x, 110))
            self.text(surf, f"{c.score} pts", self.font_s, (255, 255, 255), center=(x, 122))
        if self.tick % 60 < 40:
            self.text(surf, "ENTER para volver al menú", self.font_s, (255, 255, 200), center=(W // 2, 160))

    # -- audio -----------------------------------------------------------------
    def change_volume(self, key, delta):
        if self.settings["muted"] and delta > 0:
            self.settings["muted"] = False
        self.settings[key] = max(0, min(10, self.settings[key] + delta))
        save_settings(self.settings)
        self.sounds.play("select")

    def toggle_mute(self):
        self.settings["muted"] = not self.settings["muted"]
        save_settings(self.settings)
        self.toast = ("Sonido silenciado (M)" if self.settings["muted"] else "Sonido activado", 90)
        self.sounds.play("select")

    def go_menu(self):
        self.state = "menu"
        self.menu_sel = 0
        self.start_level = min(self.start_level, self.settings["unlocked"] - 1)
        self.sounds.set_paused(False)
        self.sounds.set_track("menu")

    def pause(self):
        self.prev_state = self.state
        self.state = "pause"
        self.pause_sel = 0
        self.sounds.set_paused(True)

    def resume(self):
        self.state = self.prev_state
        self.sounds.set_paused(False)

    # -- bucle principal -------------------------------------------------------
    def handle_menu_key(self, k):
        up = k in (pygame.K_UP, pygame.K_w)
        down = k in (pygame.K_DOWN, pygame.K_s)
        lr = -1 if k in (pygame.K_LEFT, pygame.K_a) else (1 if k in (pygame.K_RIGHT, pygame.K_d) else 0)
        item = self.MENU_ITEMS[self.menu_sel]
        if k == pygame.K_ESCAPE:
            return False
        if up or down:
            self.menu_sel = (self.menu_sel + (1 if down else -1)) % len(self.MENU_ITEMS)
            self.sounds.play("select")
        elif lr:
            if item == "players":
                self.num_players = max(1, min(4, self.num_players + lr))
                self.sounds.play("select")
            elif item == "level":
                self.start_level = (self.start_level + lr) % self.settings["unlocked"]
                self.sounds.play("select")
            elif item in ("music", "sfx"):
                self.change_volume(item, lr)
        elif k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.sounds.play("meow")
            self.start_game(self.start_level)
        return True

    def handle_pause_key(self, k):
        up = k in (pygame.K_UP, pygame.K_w)
        down = k in (pygame.K_DOWN, pygame.K_s)
        lr = -1 if k in (pygame.K_LEFT, pygame.K_a) else (1 if k in (pygame.K_RIGHT, pygame.K_d) else 0)
        item = self.PAUSE_ITEMS[self.pause_sel]
        if k in (pygame.K_ESCAPE, pygame.K_p):
            self.resume()
        elif k == pygame.K_r:
            self.load_level(self.level_idx)
        elif k == pygame.K_q:
            self.go_menu()
        elif up or down:
            self.pause_sel = (self.pause_sel + (1 if down else -1)) % len(self.PAUSE_ITEMS)
            self.sounds.play("select")
        elif lr and item in ("music", "sfx"):
            self.change_volume(item, lr)
        elif k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            if item == "resume":
                self.resume()
            elif item == "restart":
                self.load_level(self.level_idx)
            elif item == "menu":
                self.go_menu()

    def run(self):
        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    return
                if e.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
                    self.refresh_joysticks()
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_F11:
                        pygame.display.toggle_fullscreen()
                    elif e.key == pygame.K_m:
                        self.toggle_mute()
                    elif self.state == "menu":
                        if not self.handle_menu_key(e.key):
                            return
                    elif self.state in ("play", "clear"):
                        if e.key in (pygame.K_ESCAPE, pygame.K_p):
                            self.pause()
                        elif e.key == pygame.K_r and self.state == "play":
                            self.load_level(self.level_idx)
                    elif self.state == "pause":
                        self.handle_pause_key(e.key)
                    elif self.state == "end":
                        if e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                            self.go_menu()
                if e.type == pygame.JOYBUTTONDOWN:
                    if self.state == "menu" and e.button in (0, 7):
                        self.start_game(self.start_level)
                    elif self.state == "end" and e.button in (0, 7):
                        self.go_menu()
                    elif self.state in ("play", "clear") and e.button == 7:
                        self.pause()
                    elif self.state == "pause" and e.button in (0, 7):
                        self.resume()
            self.update(pygame.key.get_pressed())
            self.sounds.update()
            self.draw()
            self.clock.tick(FPS)


def write_icon(path):
    """Genera icon.ico (PNG embebido) a partir del sprite del gatito."""
    pygame.init()
    surf = make_sprite(CAT_TOP + LEGS["idle"], CAT_COLORS[0])
    big = pygame.transform.scale(surf, (256, 256))
    tmp = path + ".png"
    pygame.image.save(big, tmp)
    with open(tmp, "rb") as f:
        png = f.read()
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png), 6 + 16)
    with open(path, "wb") as f:
        f.write(header + entry + png)
    import os
    os.remove(tmp)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--icon":
        write_icon(sys.argv[2] if len(sys.argv) > 2 else "icon.ico")
    else:
        Game().run()
        pygame.quit()
