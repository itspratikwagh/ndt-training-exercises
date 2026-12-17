"""
PAUT: why 64 elements do not steer better than 16 (same probe, same pitch).

Manim Community Edition. One Scene class per story beat; build.py renders them all and joins
them into one MP4. Everything you are likely to tweak (captions, hold time, colors, the
probe and the physics knobs) is in the CONFIG block below. See README.md.

The picture is schematic, not to scale, but it follows the real rules:
  * the beam tilts toward the side that fires last (delay law),
  * a steered beam is only as strong as one element's output in that direction (the "fan"),
  * beam width and how deep you can focus come from the aperture size A = n x p.
"""
import json
import math
import subprocess
from pathlib import Path

import numpy as np
from manim import *

# ============================== CONFIG ==============================
HERE = Path(__file__).resolve().parent
NAME = HERE.name
AUDIO_DIR = HERE.parent.parent / "audio" / NAME          # video/audio/<name>/<id>.mp3

# One short caption per scene. Change the text here; the narration lives in narration.json.
CAPTIONS = {
    "S1Hook": "More elements = more steering? Let's check.",
    "S2OneElement": "Each element spreads sound in a fan.",
    "S3Delays": "Delays tilt the beam.",
    "S4Limit": "You can only steer within each element's fan.",
    "S5SixtyFour": "Same elements → same steering limit.",
    "S6Focusing": "Bigger aperture = better focusing, not more steering.",
    "S7Controls": "Steering depends on element size and pitch (keep pitch < λ/2).",
}
SUMMARY_LINES = [
    ("Steering", "→  element size & pitch", "#fbbf24"),
    ("Focusing", "→  aperture size", "#f472b6"),
    ("16 vs 64, same pitch", "→  same steering", "#7dd3fc"),
]

HOLD = 4.0          # seconds to hold still on every key idea
GAP = 0.35          # breath after each voice line before the next one starts
FONT = "Helvetica Neue"
CAPTION_SIZE = 40

BG = "#05070c"
MEDIUM = "#0f1623"
EL_IDLE = "#5b6575"
EL_ACTIVE = "#f472b6"
EL_FIRE = "#fff3b0"
BEAM = "#f472b6"
FAN = "#fbbf24"
GHOST = "#f87171"
INK = "#e5e7eb"
SOFT = "#94a3b8"

# Probe and "physics" (scene units; 1 unit ~ 135 px at 1080p)
N_PROBE = 64
PITCH = 0.16
ELEM_W = 0.12
ELEM_H = 0.17
FACE_Y = 2.55                 # where the elements touch the part
LAM = 0.40                    # wavelength used for beam width / near field
FAN_DEG = 40.0                # one element's -6 dB half-angle (strength halves at the fan edge)
STEER_START = 25.0            # first steering angle shown (degrees, + = to the right)
SWEEP = [(25, 0.0), (68, 0.42), (-68, 0.9), (0, 1.0)]   # (angle, fraction of sweep time) keyframes
# drawing order (higher = on top)
Z_BEAM, Z_MASK, Z_PROBE, Z_LABEL, Z_CAPTION = 0, 1, 2, 3, 20
# ====================================================================


# ---------------------------------------------------------------- audio
def _duration(path: Path) -> float:
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(path)])
    return float(out.decode().strip())


LINES = {ln["id"]: ln for ln in json.load(open(HERE / "narration.json"))}


def line_duration(key: str) -> float:
    p = AUDIO_DIR / f"{key}.mp3"
    if p.exists():
        return _duration(p)
    return max(1.5, len(LINES[key]["text"].split()) / 2.6)   # estimate until narration is recorded


# ---------------------------------------------------------------- physics helpers
def fan_strength(theta_deg: float, fan_deg: float = FAN_DEG) -> float:
    """One element's output vs angle, 1 straight down, 0.5 at the fan edge, fading beyond."""
    return 0.5 ** ((theta_deg / fan_deg) ** 2)


def elem_x(i: int, n: int = N_PROBE, pitch: float = PITCH) -> float:
    return (i - (n - 1) / 2) * pitch


def near_field(A: float) -> float:
    return A * A / (4 * LAM)


def focus_params(A: float, theta_deg: float, F=None):
    """Depth of the beam waist and its width. F=None: unfocused (natural focus)."""
    a = A * math.cos(math.radians(theta_deg))           # steering shrinks the projected aperture
    N = near_field(a)
    if F is None:
        fe = 0.8 * N
    else:
        fe = F / (1 + (F / N) ** 2)                      # you cannot focus much deeper than the near field
    w0 = max(1.25 * LAM * fe / a, 0.05)
    return a, fe, w0


def delay_distances(xs, theta_deg, focus=None):
    """Extra path each element waits, as a distance (bigger = fires later)."""
    if focus is None:
        s = math.sin(math.radians(theta_deg))
        d = [x * s for x in xs]
    else:
        fx, fy = focus
        r = [math.hypot(fx - x, fy) for x in xs]
        d = [-ri for ri in r]
    m = min(d)
    return [di - m for di in d]


# ---------------------------------------------------------------- drawing helpers
def caption(text: str) -> VGroup:
    t = Text(text, font=FONT, font_size=CAPTION_SIZE, color=WHITE, weight=MEDIUM_W)
    if t.width > 13.2:
        t.scale_to_fit_width(13.2)
    box = RoundedRectangle(width=t.width + 0.7, height=t.height + 0.45, corner_radius=0.18,
                           fill_color=BLACK, fill_opacity=0.8, stroke_width=0)
    g = VGroup(box, t.move_to(box)).move_to([0, -3.35, 0])
    g.set_z_index(Z_CAPTION)
    return g


MEDIUM_W = "MEDIUM"


def label(text, size=26, color=INK, weight=MEDIUM_W):
    return Text(text, font=FONT, font_size=size, color=color, weight=weight).set_z_index(Z_LABEL)


def medium_rect(top=FACE_Y):
    """The part (dark slab) plus a mask above the probe face so beams never draw above it."""
    med = Rectangle(width=14.6, height=top + 4.2, fill_color=MEDIUM, fill_opacity=1, stroke_width=0) \
        .move_to([0, (top - 4.2) / 2, 0]).set_z_index(-10)
    mask = Rectangle(width=14.6, height=4.2 - top, fill_color=BG, fill_opacity=1, stroke_width=0) \
        .move_to([0, (top + 4.2) / 2, 0]).set_z_index(Z_MASK)
    return VGroup(med, mask)


def probe(n=N_PROBE, pitch=PITCH, ew=ELEM_W, eh=ELEM_H, face=FACE_Y, cx=0.0):
    width = n * pitch + 0.3
    housing = RoundedRectangle(width=width, height=0.42, corner_radius=0.06, fill_color="#2b3340",
                               fill_opacity=1, stroke_color="#475569", stroke_width=1.5)
    housing.move_to([cx, face + eh + 0.21, 0]).set_z_index(Z_PROBE)
    els = VGroup(*[Rectangle(width=ew, height=eh, fill_color=EL_IDLE, fill_opacity=1, stroke_width=0)
                   .move_to([cx + (i - (n - 1) / 2) * pitch, face + eh / 2, 0]).set_z_index(Z_PROBE)
                   for i in range(n)])
    return housing, els


def soft_beam(origin, A, theta_deg, amp, F=None, length=7.0, color=BEAM, n_pre=22, n_post=18):
    """A soft cone: starts across the whole aperture on the probe face, tapers to its waist
    (focus) along the steering direction, then spreads gently. Bright core + faint halo."""
    a, fe, w0 = focus_params(A, theta_deg, F)
    fe = min(fe, length * 0.95)
    beta = min(0.3, LAM / a + 0.35 * math.atan(a / (2 * fe)))      # spread after the waist (half-angle)
    th = math.radians(theta_deg)
    d = np.array([math.sin(th), -math.cos(th), 0.0])
    nrm = np.array([math.cos(th), math.sin(th), 0.0])
    o = np.array(origin, dtype=float)
    waist = o + d * fe
    ts = np.linspace(0, 1, n_pre)
    us = np.linspace(0, length - fe, n_post)[1:]
    g = VGroup()
    for k, op in ((2, 0.08), (1, 0.18), (0, 0.6)):
        sides = []
        for sgn in (-1, 1):
            p0 = o + sgn * np.array([A / 2, 0, 0])
            p2 = waist + sgn * nrm * w0 / 2
            p1 = p2 - d * fe * 0.55
            pts = []
            for t in ts:      # quadratic Bezier from the aperture edge to the waist edge
                q = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2
                pts.append(q + sgn * nrm * k * (0.04 + 0.09 * t * fe))
            for u in us:
                half = math.sqrt((w0 / 2) ** 2 + (math.tan(beta) * u) ** 2)
                pts.append(waist + d * u + sgn * nrm * (half + k * (0.04 + 0.09 * (fe + u))))
            sides.append(pts)
        g.add(Polygon(*sides[0], *reversed(sides[1]), stroke_width=0, fill_color=color, fill_opacity=op * amp))
    g.set_z_index(Z_BEAM)
    return g


def cone(origin, theta_deg, half_deg, length, color, amp, base=0.5):
    """Plain soft cone, used for the schematic pitch panel."""
    o = np.array(origin, dtype=float)
    th = math.radians(theta_deg)
    nrm = np.array([math.cos(th), math.sin(th), 0.0])
    g = VGroup()
    for k, op in ((1.9, 0.08), (1.4, 0.2), (1.0, 0.6)):
        pts = [o - nrm * base / 2]
        for j in range(13):
            a_ = th - math.radians(half_deg * k) + j / 12 * 2 * math.radians(half_deg * k)
            pts.append(o + length * np.array([math.sin(a_), -math.cos(a_), 0]))
        pts.append(o + nrm * base / 2)
        g.add(Polygon(*pts, stroke_width=0, fill_color=color, fill_opacity=op * amp))
    g.set_z_index(Z_BEAM)
    return g


def fan_edges(origin, fan_deg=FAN_DEG, length=5.4, color=FAN):
    o = np.array(origin, dtype=float)
    g = VGroup()
    for sgn in (-1, 1):
        th = math.radians(sgn * fan_deg)
        end = o + length * np.array([math.sin(th), -math.cos(th), 0])
        g.add(DashedLine(o, end, color=color, stroke_width=4, dash_length=0.16, dashed_ratio=0.55))
    return g.set_z_index(Z_LABEL)


def fan_fill(origin, fan_deg=FAN_DEG, radius=5.2, color=FAN):
    g = VGroup()
    for k, op in ((1.45, 0.05), (1.0, 0.09)):
        half = math.radians(min(85, fan_deg * k))
        g.add(AnnularSector(inner_radius=0, outer_radius=radius, angle=2 * half,
                            start_angle=-PI / 2 - half, arc_center=origin,
                            fill_color=color, fill_opacity=op, stroke_width=0))
    return g


def fan_rings(origin, s, fan_deg=FAN_DEG, spacing=0.55, count=10, segs=44, max_r=6.0):
    """Expanding wavefronts from one element, brightest straight down, fading toward the sides."""
    g = VGroup()
    for k in range(count):
        r = s - k * spacing
        if r <= 0.02 or r > max_r:
            continue
        fade = 1 - r / max_r
        for j in range(segs):
            a0 = -PI + PI * j / segs
            a1 = -PI + PI * (j + 1) / segs
            mid = (a0 + a1) / 2
            theta = math.degrees(mid + PI / 2)
            op = fan_strength(theta, fan_deg) * fade
            if op < 0.03:
                continue
            g.add(Arc(radius=r, start_angle=a0, angle=a1 - a0, arc_center=origin,
                      stroke_color=WHITE, stroke_width=3, stroke_opacity=op))
    return g


class StrengthMeter(VGroup):
    """Vertical bar on the right: how strong the steered beam is."""

    def __init__(self, tracker_fn, **kw):
        super().__init__(**kw)
        self.frame = RoundedRectangle(width=0.5, height=3.0, corner_radius=0.08, stroke_color=SOFT,
                                      stroke_width=2).move_to([6.35, 0.6, 0])
        self.title = label("beam\nstrength", 22, SOFT).next_to(self.frame, UP, buff=0.15)
        half = DashedLine(self.frame.get_left() + 0 * UP, self.frame.get_right(), color=FAN,
                          stroke_width=2, dash_length=0.06).move_to(self.frame.get_center())
        self.half = half
        self.fill = always_redraw(lambda: self._bar(tracker_fn()))
        self.add(self.frame, self.title, half, self.fill)
        self.set_z_index(Z_LABEL)

    def _bar(self, v):
        h = max(0.02, 2.9 * v)
        bottom = self.frame.get_bottom() + 0.05 * UP
        return Rectangle(width=0.4, height=h, fill_color=BEAM, fill_opacity=0.9, stroke_width=0) \
            .move_to(bottom + h / 2 * UP)


_text_cache = {}


def cached_label(s, size=30, color=INK):
    key = (s, size, color)
    if key not in _text_cache:
        _text_cache[key] = label(s, size, color)
    return _text_cache[key].copy()


# ---------------------------------------------------------------- base scene
class Base(Scene):
    def setup(self):
        self.camera.background_color = BG

    def say(self, key: str) -> float:
        """Start a voice line now; return how long it lasts (plus a breath)."""
        p = AUDIO_DIR / f"{key}.mp3"
        if p.exists():
            self.add_sound(str(p))
        return line_duration(key) + GAP

    def key_idea(self, name, voice=None, *anims):
        """Show the scene's caption, optionally speak a line, then hold still for HOLD seconds."""
        d = self.say(voice) if voice else 0
        cap = caption(CAPTIONS[name])
        self.play(FadeIn(cap, shift=0.15 * UP), *anims, run_time=0.8)
        self.wait(max(HOLD, d - 0.8))
        return cap

    def stage(self, active=range(24, 40)):
        med = medium_rect()
        housing, els = probe()
        for i in active:
            els[i].set_fill(EL_ACTIVE)
        self.add(med, housing, els)
        return med, housing, els


def delay_bars(xs, dist, height=0.6):
    dmax = max(max(dist), 1e-6)
    scale = height / max(dmax, 0.55)
    return VGroup(*[Rectangle(width=ELEM_W, height=max(0.015, di * scale), fill_color=EL_ACTIVE,
                              fill_opacity=0.35, stroke_color=EL_ACTIVE, stroke_width=1.2)
                    .move_to([x, FACE_Y + 0.62 + max(0.015, di * scale) / 2, 0])
                    for x, di in zip(xs, dist)]).set_z_index(Z_PROBE)


# ---------------------------------------------------------------- scenes
class S1Hook(Base):
    def construct(self):
        self.add(medium_rect())
        housing, els = probe()
        d = self.say("s1_hook")
        self.play(FadeIn(housing, shift=0.2 * DOWN), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(e, scale=0.5) for e in els], lag_ratio=0.03), run_time=1.5)
        self.play(FadeIn(caption(CAPTIONS["S1Hook"]), shift=0.15 * UP), run_time=0.6)
        self.wait(max(2.0, d - 2.9))


class S2OneElement(Base):
    def construct(self):
        med, housing, els = self.stage(active=[])
        k = 32
        origin = np.array([elem_x(k), FACE_Y, 0])
        tag = label("one element", 26, EL_FIRE).next_to(housing, UP, buff=0.12).set_x(origin[0])
        self.play(els[k].animate.set_fill(EL_FIRE), Indicate(els[k], color=EL_FIRE, scale_factor=1.8),
                  FadeIn(tag), run_time=0.9)
        s = ValueTracker(0)
        rings = always_redraw(lambda: fan_rings(origin, s.get_value()))
        self.add(rings)
        d = self.say("s2_one")
        self.play(s.animate.set_value(7.0), run_time=max(d, 4.5), rate_func=linear)
        self.remove(rings)
        self.key_idea("S2OneElement", None, FadeIn(fan_fill(origin)), Create(fan_edges(origin)))


class S3Delays(Base):
    def construct(self):
        act = list(range(24, 40))
        med, housing, els = self.stage(active=[])
        xs = [elem_x(i) for i in act]
        dist = delay_distances(xs, STEER_START)
        dmax = max(dist)
        bars = delay_bars(xs, dist)
        first = label("fires first", 22, SOFT).next_to(bars[0], LEFT, buff=0.2).align_to(bars[0], DOWN)
        last = label("fires last", 22, EL_FIRE).next_to(bars[-1], RIGHT, buff=0.2).align_to(bars[-1], UP)

        s = ValueTracker(-0.05)
        th = math.radians(STEER_START)
        dvec = np.array([math.sin(th), -math.cos(th), 0])

        def fired():
            g = VGroup()
            for x, di in zip(xs, dist):
                age = s.get_value() - di
                col = EL_FIRE if 0 <= age < 0.35 else (EL_ACTIVE if age >= 0.35 else "#7a3d5f")
                g.add(Rectangle(width=ELEM_W, height=ELEM_H, fill_color=col, fill_opacity=1, stroke_width=0)
                      .move_to([x, FACE_Y + ELEM_H / 2, 0]))
            return g.set_z_index(Z_PROBE + 0.5)

        def wavelets():
            g = VGroup()
            for x, di in zip(xs, dist):
                r = s.get_value() - di
                for k, op in ((0, 0.55), (1, 0.22)):
                    rr = r - k * 0.45
                    if 0.02 < rr < 7.5:
                        g.add(Arc(radius=rr, start_angle=-PI, angle=PI, arc_center=[x, FACE_Y, 0],
                                  stroke_color=WHITE, stroke_width=2, stroke_opacity=op))
            return g.set_z_index(Z_BEAM + 0.5)

        def envelope():
            v = s.get_value()
            if v - dist[-1] <= 0.05:
                return VGroup()
            pa = np.array([xs[0], FACE_Y, 0]) + dvec * (v - dist[0])
            pb = np.array([xs[-1], FACE_Y, 0]) + dvec * (v - dist[-1])
            return Line(pa, pb, color=WHITE, stroke_width=7).set_z_index(Z_BEAM + 0.6)

        d1 = self.say("s3_fire")
        self.play(*[els[i].animate.set_fill("#7a3d5f") for i in act],
                  LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.05),
                  FadeIn(first), FadeIn(last), run_time=1.4)
        lit, wl, env = always_redraw(fired), always_redraw(wavelets), always_redraw(envelope)
        self.add(lit, wl, env)
        self.play(s.animate.set_value(dmax + 2.2), run_time=max(d1 - 1.4, 3.2), rate_func=linear)
        d2 = self.say("s3_tilt")
        beam = soft_beam([0, FACE_Y, 0], 16 * PITCH, STEER_START, 1.0, length=8)
        self.play(s.animate.set_value(dmax + 6.0), FadeIn(beam), run_time=max(d2, 3.5), rate_func=linear)
        self.remove(wl, env)
        arrow = Arrow(start=[0, FACE_Y - 0.3, 0], end=np.array([0, FACE_Y - 0.3, 0]) + 3.4 * dvec,
                      color=WHITE, stroke_width=5, buff=0, max_tip_length_to_length_ratio=0.08).set_z_index(Z_LABEL)
        self.key_idea("S3Delays", None, GrowArrow(arrow))


class _SweepScene(Base):
    """Shared by scenes 4 and 5: sweep the steering angle inside the element fan."""
    ACTIVE = range(24, 40)
    FOCUS = None          # None = natural (unfocused) beam; a number = focal distance along the beam
    VOICE = ("s4_sweep", "s4_fade", "s4_key")
    NAME = "S4Limit"
    MIN_SWEEP = 7.0

    def bars_for(self, xs, theta):
        focus = None
        if self.FOCUS is not None:
            t = math.radians(theta)
            focus = (self.FOCUS * math.sin(t), -self.FOCUS * math.cos(t))
        return delay_bars(xs, delay_distances(xs, theta, focus))

    def intro(self, housing):
        pass

    def construct(self):
        act = list(self.ACTIVE)
        med, housing, els = self.stage(active=act)
        xs = [elem_x(i) for i in act]
        A = len(act) * PITCH
        origin = np.array([0, FACE_Y, 0])
        ang = ValueTracker(STEER_START)
        beam = always_redraw(lambda: soft_beam(origin, A, ang.get_value(), fan_strength(ang.get_value()),
                                               F=self.FOCUS, length=8))
        bars = always_redraw(lambda: self.bars_for(xs, ang.get_value()))
        d1 = self.say(self.VOICE[0])
        self.play(FadeIn(beam), FadeIn(bars), run_time=0.8)
        t_intro = self.intro(housing)

        edges = fan_edges(origin)
        fan_tag = label("one element's fan", 24, FAN).move_to([-4.6, 0.2, 0])
        meter = StrengthMeter(lambda: fan_strength(ang.get_value()))
        half_tag = label("half", 18, FAN).next_to(meter.half, LEFT, buff=0.1)
        angle_txt = always_redraw(lambda: cached_label(f"{ang.get_value():+.0f}°", 34, BEAM)
                                  .move_to([6.35, -1.35, 0]))
        self.play(Create(edges), FadeIn(fan_tag), FadeIn(meter), FadeIn(half_tag), FadeIn(angle_txt), run_time=1.2)
        self.wait(max(0.2, d1 - 2.0 - (t_intro or 0)))

        d2 = self.say(self.VOICE[1])
        total = max(d2 + 2.5, self.MIN_SWEEP)
        prev_f = SWEEP[0][1]
        for a, f in SWEEP[1:]:
            self.play(ang.animate.set_value(a), run_time=total * (f - prev_f), rate_func=smooth)
            prev_f = f
        self.key_idea(self.NAME, self.VOICE[2], ang.animate.set_value(STEER_START))


class S4Limit(_SweepScene):
    pass


class S5SixtyFour(_SweepScene):
    ACTIVE = range(0, 64)
    FOCUS = 4.6
    VOICE = ("s5_64", "s5_same", "s5_key")
    NAME = "S5SixtyFour"

    def intro(self, housing):
        y = FACE_Y - 0.12
        b16 = BraceBetweenPoints([elem_x(24) - ELEM_W / 2, y, 0], [elem_x(39) + ELEM_W / 2, y, 0],
                                 direction=DOWN, color=SOFT).set_z_index(Z_LABEL)
        t16 = label("16", 26, SOFT).next_to(b16, DOWN, buff=0.08)
        b64 = BraceBetweenPoints([elem_x(0) - ELEM_W / 2, y, 0], [elem_x(63) + ELEM_W / 2, y, 0],
                                 direction=DOWN, color=EL_ACTIVE).set_z_index(Z_LABEL)
        t64 = label("64 elements: 4× the aperture, same pitch", 28, EL_ACTIVE).next_to(b64, DOWN, buff=0.1)
        self.play(FadeIn(b16), FadeIn(t16), run_time=0.5)
        self.play(ReplacementTransform(b16, b64), ReplacementTransform(t16, t64), run_time=1.3)
        self.wait(0.8)
        self.play(FadeOut(b64), FadeOut(t64), run_time=0.5)
        return 3.1


class S6Focusing(Base):
    def construct(self):
        sc, face = 0.6, FACE_Y - 0.45
        self.add(medium_rect(top=face))
        panels = {"16": (-3.55, 16), "64": (3.55, 64)}
        self.add(DashedLine([0, face + 0.9, 0], [0, -2.8, 0], color="#334155", stroke_width=2).set_z_index(Z_LABEL))
        F = ValueTracker(2.4)
        for name, (cx, n) in panels.items():
            housing, els = probe(n=n, pitch=PITCH * sc, ew=ELEM_W * sc, eh=ELEM_H * 0.8, face=face, cx=cx)
            for e in els:
                e.set_fill(EL_ACTIVE)
            self.add(housing, els, label(f"{n} elements", 30, INK).next_to(housing, UP, buff=0.15).set_x(cx))

        def panel_beams():
            g = VGroup()
            for name, (cx, n) in panels.items():
                A = n * PITCH
                _, fe, w0 = focus_params(A, 0, F.get_value())
                b = soft_beam([0, 0, 0], A, 0, 1.0, F=F.get_value(), length=9.5)
                b.scale(sc, about_point=ORIGIN).shift([cx, face, 0])
                spot = Line([cx - w0 * sc / 2, face - fe * sc, 0], [cx + w0 * sc / 2, face - fe * sc, 0],
                            color=WHITE, stroke_width=6).set_z_index(Z_LABEL)
                g.add(b, spot)
            return g

        def target_line():
            y = face - F.get_value() * sc
            ln = DashedLine([-6.9, y, 0], [6.9, y, 0], color=FAN, stroke_width=2.5, dash_length=0.12)
            t = cached_label("focus here", 22, FAN).next_to(ln, UP, buff=0.05).set_x(-5.9)
            return VGroup(ln, t).set_z_index(Z_LABEL)

        beams, tgt = always_redraw(panel_beams), always_redraw(target_line)
        d1 = self.say("s6_what")
        self.play(FadeIn(beams), FadeIn(tgt), run_time=1.0)
        self.wait(max(0.3, d1 - 1.0))
        d2 = self.say("s6_spot")
        self.wait(1.6)
        self.play(F.animate.set_value(7.2), run_time=max(d2 - 1.6, 3.5), rate_func=smooth)
        self.key_idea("S6Focusing", "s6_key")


class S7Controls(Base):
    def construct(self):
        top = 2.0
        self.add(medium_rect(top=top))
        self.add(DashedLine([0, 3.7, 0], [0, -2.8, 0], color="#334155", stroke_width=2).set_z_index(Z_LABEL))

        # ---- left: element size vs fan width
        lx = -3.55
        ew = ValueTracker(0.95)

        def fan_for(w):              # schematic: narrower element -> wider fan
            return 28 + (0.95 - w) / 0.65 * 40

        def left_group():
            w = ew.get_value()
            fd = fan_for(w)
            o = np.array([lx, top, 0])
            el = Rectangle(width=w, height=0.32, fill_color=EL_FIRE, fill_opacity=1, stroke_width=0) \
                .move_to(o + 0.16 * UP).set_z_index(Z_PROBE)
            ruler = VGroup(Line(o + [-w / 2, 0.55, 0], o + [w / 2, 0.55, 0], color=INK, stroke_width=3),
                           Line(o + [-w / 2, 0.45, 0], o + [-w / 2, 0.65, 0], color=INK, stroke_width=3),
                           Line(o + [w / 2, 0.45, 0], o + [w / 2, 0.65, 0], color=INK, stroke_width=3)
                           ).set_z_index(Z_LABEL)
            return VGroup(fan_fill(o, fd, radius=3.0), fan_edges(o, fd, length=3.2), el, ruler)

        ltitle = label("element size", 30, INK).move_to([lx, 3.45, 0])
        ltag = label("smaller element → wider fan", 26, FAN).move_to([lx, -1.9, 0])

        # ---- right: pitch vs grating lobes
        rx, lam, steer, n = 3.55, 1.2, 40.0, 8
        p = ValueTracker(0.45)

        def right_group():
            pv = p.get_value()
            xs = [rx + (i - (n - 1) / 2) * pv for i in range(n)]
            o = np.array([rx, top, 0])
            g = VGroup(*[Rectangle(width=0.3, height=0.26, fill_color=EL_ACTIVE, fill_opacity=1, stroke_width=0)
                         .move_to([x, top + 0.13, 0]).set_z_index(Z_PROBE) for x in xs])
            g.add(cone(o, steer, 7, 3.9, BEAM, 0.9))
            col = GHOST if pv > lam / 2 else "#86efac"
            br = BraceBetweenPoints([xs[3], top + 0.32, 0], [xs[4], top + 0.32, 0], direction=UP,
                                    color=col).set_z_index(Z_LABEL)
            g.add(br)
            s = math.sin(math.radians(steer)) - lam / pv
            if s >= -1:
                gth = math.degrees(math.asin(s))
                grow = min(1.0, (s + 1) / 0.3)
                g.add(cone(o, gth, 7, 3.6, GHOST, 0.55 * grow))
                gd = math.radians(gth)
                tip = o + 3.9 * np.array([math.sin(gd), -math.cos(gd), 0])
                g.add(cached_label("grating lobe", 24, GHOST).move_to(tip + [0.2, -0.25, 0]).set_opacity(grow))
            return g

        rtitle = label("pitch (spacing)", 30, INK).move_to([rx - 1.4, 3.45, 0])
        ruler = VGroup(label("λ/2 =", 26, FAN).move_to([rx + 1.35, 3.45, 0]),
                       Line([rx + 1.95, 3.45, 0], [rx + 1.95 + lam / 2, 3.45, 0], color=FAN, stroke_width=6)
                       ).set_z_index(Z_LABEL)

        cap = caption(CAPTIONS["S7Controls"])
        d1 = self.say("s7_elem")
        self.play(FadeIn(ltitle), FadeIn(always_redraw(left_group)), FadeIn(cap, shift=0.15 * UP), run_time=1.0)
        self.play(ew.animate.set_value(0.3), run_time=max(d1 - 1.6, 3.0), rate_func=smooth)
        self.play(FadeIn(ltag), run_time=0.6)
        d2 = self.say("s7_pitch")
        self.play(FadeIn(rtitle), FadeIn(ruler), FadeIn(always_redraw(right_group)), run_time=0.8)
        self.play(p.animate.set_value(0.95), run_time=max(d2 - 0.8, 4.0), rate_func=smooth)
        self.wait(HOLD)


class S8Summary(Base):
    def construct(self):
        heads = VGroup(*[label(h, 46, c, weight="BOLD") for h, _, c in SUMMARY_LINES]) \
            .arrange(DOWN, aligned_edge=RIGHT, buff=0.6)
        tails = VGroup(*[label(t, 46, INK) for _, t, _ in SUMMARY_LINES])
        for h, t in zip(heads, tails):
            t.next_to(heads, RIGHT, buff=0.35).set_y(h.get_y())
            t.align_to(heads, RIGHT).shift((heads.get_right()[0] + 0.35 - t.get_left()[0]) * RIGHT)
        rows = VGroup(heads, tails).move_to(ORIGIN)
        card = RoundedRectangle(width=rows.width + 1.4, height=rows.height + 1.4, corner_radius=0.3,
                                fill_color="#111827", fill_opacity=1, stroke_color="#334155", stroke_width=2)
        card.move_to(rows)
        title = label("Remember", 30, SOFT).next_to(card, UP, buff=0.25)
        d = self.say("s8_sum")
        self.play(FadeIn(card), FadeIn(title), run_time=0.6)
        for h, t in zip(heads, tails):
            self.play(FadeIn(VGroup(h, t), shift=0.2 * RIGHT), run_time=0.7)
        self.wait(max(HOLD, d - 2.7))


SCENES = ["S1Hook", "S2OneElement", "S3Delays", "S4Limit", "S5SixtyFour", "S6Focusing", "S7Controls", "S8Summary"]
