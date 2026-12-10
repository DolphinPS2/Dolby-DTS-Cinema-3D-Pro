import os
os.makedirs(os.path.expanduser("~/.config/dolby-dts-cinema-3d"), exist_ok=True)
import os
import math, json, struct, threading, subprocess, time, random
import numpy as np
from PySide6.QtWidgets import QWidget, QFrame
from PySide6.QtCore import Qt, QTimer, Signal, QRectF
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QRadialGradient, QPen, QFont, QBrush, QPainterPath, QFontMetricsF

LOG_PATH = os.path.join(os.path.expanduser("~/.config/dolby-dts-cinema-3d"), "audio_spy.log")

def write_log(msg):
    try:
        with open(LOG_PATH, "a") as f: f.write(f"[{time.strftime('%H:%M:%S')}] {msg}" + chr(10))
    except Exception: pass

def shade(hex_col, factor):
    c = QColor(hex_col)
    return QColor(min(255, max(0, int(round(c.red() * factor)))), min(255, max(0, int(round(c.green() * factor)))), min(255, max(0, int(round(c.blue() * factor)))), c.alpha())

def lerp_color(c1, c2, t):
    return QColor(int(c1.red() + (c2.red() - c1.red()) * t), int(c1.green() + (c2.green() - c1.green()) * t), int(c1.blue() + (c2.blue() - c1.blue()) * t))

def draw_shimmer(p, rect, font, text, bc, glint, pos, align=Qt.AlignLeft | Qt.AlignVCenter, act=True):
    fm = QFontMetricsF(font)
    tw = fm.horizontalAdvance(text)
    x = rect.x() + (rect.width() - tw) * 0.5 if (align & Qt.AlignHCenter) else rect.x()
    y = rect.y() + (rect.height() + fm.ascent() - fm.descent()) * 0.5
    path = QPainterPath()
    path.addText(x, y, font, text)
    p.setPen(Qt.NoPen)
    if act and -0.35 <= pos <= 1.35 and tw > 0:
        g = QLinearGradient(x, 0, x + max(tw, 80.0), 0)
        g.setColorAt(0.0, bc)
        g.setColorAt(max(0.0, min(1.0, pos - 0.22)), bc)
        g.setColorAt(max(0.0, min(1.0, pos)), glint)
        g.setColorAt(max(0.0, min(1.0, pos + 0.22)), bc)
        g.setColorAt(1.0, bc)
        p.setBrush(QBrush(g))
    else:
        p.setBrush(bc)
    p.drawPath(path)

class Recess3DFrame(QFrame):
    def __init__(self, bg_hex, brd_hex, rad=16):
        super().__init__()
        self.bg_hex, self.brd_hex, self.rad = bg_hex, brd_hex, rad

    def set_colors(self, bg_hex, brd_hex):
        self.bg_hex, self.brd_hex = bg_hex, brd_hex; self.update()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(shade(self.bg_hex, 0.68)); p.setPen(QPen(QColor(self.brd_hex), 1.2))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0), self.rad, self.rad)
        inner = QRectF(2.0, 2.0, self.width() - 4.0, self.height() - 3.0)
        grad = QLinearGradient(0, inner.top(), 0, inner.bottom())
        grad.setColorAt(0.0, shade(self.bg_hex, 0.85)); grad.setColorAt(1.0, shade(self.bg_hex, 1.08))
        p.setBrush(grad); p.setPen(Qt.NoPen); p.drawRoundedRect(inner, max(4, self.rad - 2), max(4, self.rad - 2))

class Bevel3DButton(QWidget):
    clicked = Signal(str, str)

    def __init__(self, title, fname, desc, tag, is_power=False):
        super().__init__()
        self.title, self.fname, self.desc, self.tag, self.is_power = title, fname, desc, tag, is_power
        self.active = self.pressed = self.hovered = False
        self.flash_alpha, self.sh_pos, self.skin = 0, 2.0, None
        self.sh_wait = random.uniform(1.0, 14.0)
        self.sh_spd = random.uniform(0.016, 0.028)
        self.setCursor(Qt.PointingHandCursor)
        if is_power: self.setFixedHeight(64)
        else: self.setMinimumHeight(82)
        self.ft = QTimer(self); self.ft.timeout.connect(self._fade); self.ft.start(25)

    def set_skin(self, skin): self.skin = skin; self.update()
    def set_active(self, st): self.active = st; self.update()
    def _fade(self):
        if self.sh_wait > 0:
            self.sh_wait -= 0.025
            if self.sh_wait <= 0:
                self.sh_pos = -0.25
                self.sh_spd = random.uniform(0.016, 0.028)
        else:
            self.sh_pos += self.sh_spd
            if self.sh_pos > 1.35:
                self.sh_wait = random.uniform(5.5, 18.0)
        if self.flash_alpha > 0: self.flash_alpha = max(0, self.flash_alpha - 12)
        self.update()
    def enterEvent(self, e): self.hovered = True; self.update()
    def leaveEvent(self, e): self.hovered = self.pressed = False; self.update()
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton: self.pressed = True; self.flash_alpha = 150; self.update()
    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.pressed:
            self.pressed = False; self.update()
            if self.rect().contains(e.pos()): self.clicked.emit(self.fname, self.title)

    def paintEvent(self, event):
        if not self.skin: return
        c = self.skin["c"]
        if self.is_power: top_h, bot_h, brd_h, txt_h = (c[23], c[24], c[25], "#FFFFFF") if not self.active else (c[26], c[23], "#FFFFFF", c[27])
        elif self.active: top_h, bot_h, brd_h, txt_h = c[20], c[21], c[4], c[22]
        else: top_h, bot_h, brd_h, txt_h = c[14], c[15], c[16], c[17]
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        w, h, rad, pb, po = self.width(), self.height(), 13.0, 4.0, (2.5 if self.pressed else 0.0)
        p.setPen(Qt.NoPen); p.setBrush(shade(bot_h, 0.50)); p.drawRoundedRect(QRectF(0.5, 2.0, w - 1.0, h - 2.0), rad, rad)
        p.setBrush(shade(top_h, 1.35 if (self.hovered or self.active) else 1.28)); p.drawRoundedRect(QRectF(0.5, 0.5 + po, w - 1.0, h - pb - 0.5), rad, rad)
        fr = QRectF(0.8, 1.8 + po, w - 1.6, h - pb - 2.0)
        grad = QLinearGradient(0, fr.top(), 0, fr.bottom())
        grad.setColorAt(0.0, shade(top_h, 1.12 if self.hovered else 1.0)); grad.setColorAt(1.0, QColor(bot_h))
        p.setBrush(grad); p.setPen(QPen(QColor(c[4] if (self.active or self.hovered) else brd_h), 1.6 if self.active else 1.1)); p.drawRoundedRect(fr, rad - 0.5, rad - 0.5)
        if self.flash_alpha > 0: p.setBrush(QColor(255, 255, 255, self.flash_alpha)); p.setPen(Qt.NoPen); p.drawRoundedRect(fr, rad - 0.5, rad - 0.5)

        is_wide = (w >= 450 and h >= 105)
        sc = max(1.0, min(w / 350.0, h / 84.0)) if not self.is_power else (1.25 if w >= 1300 else 1.0)
        tx, ty = 14.0 * sc, (7.0 if self.is_power else 10.0 * sc) + po
        f_sz = int(round((12 if self.is_power else 11.5) * sc))
        p.setFont(QFont("Noto Sans", f_sz, QFont.Black))
        t_h = int(24 * sc)
        t_rect = QRectF(tx, ty, w - 115, t_h)
        p.setPen(QColor(0, 0, 0, 185)); p.drawText(t_rect.translated(0, 1.5), Qt.AlignLeft | Qt.AlignVCenter, self.title)

        bc = QColor(txt_h)
        glint = QColor("#FFFFFF") if bc.lightness() < 205 else QColor(c[5])
        draw_shimmer(p, t_rect, p.font(), self.title, bc, glint, self.sh_pos, Qt.AlignLeft | Qt.AlignVCenter, self.sh_wait <= 0)

        if self.desc:
            p.setFont(QFont("Noto Sans", int(round(9.2 * sc)))); p.setPen(QColor("#334155" if QColor(c[14]).lightness() > 160 else c[6]))
            p.drawText(QRectF(tx, ty + t_h + 4 * sc, w - 32, h - t_h - 18), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, self.desc)

        if self.tag:
            bw_t, bh_t = 68.0 * min(1.2, sc), 20.0 * min(1.2, sc)
            bx, by = w - bw_t - 14.0, ty + 2.0
            p.setBrush(QColor(c[26] if self.active else c[11])); p.setPen(QPen(QColor(c[4] if self.active else c[12]), 1.2))
            p.drawRoundedRect(QRectF(bx, by, bw_t, bh_t), 6.0, 6.0)
            p.setFont(QFont("Noto Sans", int(round(8.2 * min(1.2, sc))), QFont.Black)); p.setPen(QColor(c[27] if self.active else c[13]))
            p.drawText(QRectF(bx, by, bw_t, bh_t), Qt.AlignCenter, self.tag)

class VfdDisplayWidget(Recess3DFrame):
    def __init__(self):
        super().__init__("#131116", "#D4AF37", rad=18)
        self.skin = None
        self.main_text, self.status_text = "DOLBY ATMOS 3D", "СИГНАЛ: DIRECT AUDIO [BYPASS]"
        self.wave_pos, self.phase, self.breath_t, self.flow = -0.3, 0.0, 0.0, 0.0
        self.w_cols = [QColor("#FFD54F"), QColor("#FFA000"), QColor("#FF8F00"), QColor("#FFE082")]
        self.cur_amp = self.tgt_amp = 0.5
        self.tgt_lvl = self.smooth_lvl = self.vel_lvl = 0.0
        self.running = True
        self.setMinimumHeight(124)
        open(LOG_PATH, "w").write("=== START AUDIO SPY ===" + chr(10))
        threading.Thread(target=self._audio_spy, daemon=True).start()
        self.anim = QTimer(self); self.anim.timeout.connect(self._tick); self.anim.start(25)

    def stop(self):
        self.running = False
        if getattr(self, "_proc", None) and self._proc.poll() is None:
            try: self._proc.terminate()
            except Exception: pass

    def _find_active_monitor(self):
        try:
            out = subprocess.check_output(["pactl", "list", "short", "sources"], text=True)
            mons = [l.split("	")[1] for l in out.splitlines() if len(l.split("	")) >= 2 and ".monitor" in l.split("	")[1]]
            run = [l.split("	")[1] for l in out.splitlines() if len(l.split("	")) >= 2 and ".monitor" in l.split("	")[1] and "RUNNING" in l]
            for pool in (run, mons):
                for m in pool:
                    if "dolby_surround" in m: return m
            return run[0] if run else (mons[0] if mons else "@DEFAULT_MONITOR@")
        except Exception as e:
            write_log(f"ERR sources: {e}"); return "@DEFAULT_MONITOR@"

    def _audio_spy(self):
        while self.running:
            mon = self._find_active_monitor()
            try:
                proc = subprocess.Popen(["parec", f"--device={mon}", "--rate=16000", "--channels=1", "--format=s16le", "--latency-msec=40"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                cnt = 0
                while self.running and proc.poll() is None:
                    data = proc.stdout.read(1024)
                    if not data or len(data) < 512: break
                    cnt += 1
                    if cnt % 45 == 0 and self._find_active_monitor() != mon:
                        proc.terminate(); break
                    arr = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
                    spec = np.abs(np.fft.rfft(arr * np.hanning(len(arr))))
                    low, mid, high = float(np.mean(spec[1:10])), float(np.mean(spec[10:110])), float(np.mean(spec[110:250]))
                    al, am, ah = min(1.0, max(0.0, (low - 0.14) / 0.70)), min(1.0, max(0.0, (mid - 0.025) / 0.18)), min(1.0, max(0.0, (high - 0.015) / 0.07))
                    hits = (1 if al > 0.22 else 0) + (1 if am > 0.20 else 0) + (1 if ah > 0.22 else 0)
                    ss = al + am + ah
                    self.tgt_lvl = 0.0 if hits == 0 else (0.14 + 0.12 * min(1.0, ss) if hits == 1 else (0.45 + 0.18 * min(1.0, ss / 2.0) if hits == 2 else 0.78 + 0.22 * min(1.0, ss / 2.5)))
            except Exception: self.tgt_lvl = 0.0
            time.sleep(0.5)

    def set_skin(self, skin):
        self.skin = skin; self.set_colors(skin["c"][3], skin["c"][4])

    def set_readout(self, main_t, status_t, wave_cfg=("#00E5FF", "#FF4081", 1.0)):
        self.main_text, self.status_text = main_t.upper(), status_t.upper()
        self.tgt_amp = float(wave_cfg[2]); self.update()

    def _tick(self):
        self.wave_pos = -0.3 if self.wave_pos > 1.4 else self.wave_pos + 0.014
        self.breath_t += 0.018
        self.flow = (self.flow + 0.0022 + 0.0065 * self.smooth_lvl) % 1.0
        self.vel_lvl = (self.vel_lvl + (self.tgt_lvl - self.smooth_lvl) * 0.0018) * 0.90
        self.smooth_lvl = min(1.0, max(0.0, self.smooth_lvl + self.vel_lvl))
        self.phase += 0.016 + 0.005 * math.sin(self.breath_t * 0.7) + 0.032 * self.smooth_lvl
        if self.skin:
            tw = self.skin.get("wave", [self.skin["c"][4]]*4)
            for idx_c in range(4): self.w_cols[idx_c] = lerp_color(self.w_cols[idx_c], QColor(tw[idx_c]), 0.07)
        self.cur_amp += (self.tgt_amp - self.cur_amp) * 0.05
        self.update()

    def _draw_aurora_cloud(self, p, w, h):
        p.save()
        cp = QPainterPath(); cp.addRoundedRect(QRectF(3.0, 3.0, w - 6.0, h - 5.0), 15.0, 15.0); p.setClipPath(cp)
        c0, c1, c2, c3 = self.w_cols
        mid_y = h * (0.85 - 0.03 * (0.5 + 0.5 * math.sin(self.breath_t)) - 0.54 * self.smooth_lvl)
        bg = QLinearGradient(0, 0, w, 0)
        al = int(42 + 68 * self.smooth_lvl)
        for i in range(17):
            nx = i / 16.0
            w_mix = 0.5 + 0.5 * math.cos(nx * math.pi * 2.0 - self.flow * math.pi * 2.0)
            qc = lerp_color(lerp_color(c0, c1, nx), lerp_color(c2, c3, 1.0 - nx), w_mix)
            qc.setAlpha(al); bg.setColorAt(nx, qc)
        p.fillRect(QRectF(0, 0, w, h), bg)
        layers = [(c0, c1, c2, 1.0, 0.0, 16.0, 115, -11.0, 1.0), (c3, c2, c1, 1.42, 1.8, 13.0, 105, 0.0, -0.85), (c1, c3, c0, 2.05, 3.4, 9.5, 95, 10.0, 0.75)]
        amp_s = max(0.45, self.cur_amp) * (0.55 + 0.75 * self.smooth_lvl)
        for k0, k1, k2, freq, off, bh, alpha, y_spread, dir_m in layers:
            layer_y = mid_y + y_spread * (0.15 + 0.85 * self.smooth_lvl)
            ridge = QPainterPath(); fill_p = QPainterPath(); fill_p.moveTo(0, h)
            for i in range(65):
                nx = i / 64.0
                env = 0.25 + 0.75 * (math.sin(nx * math.pi) ** 1.2)
                yw = math.sin(nx * 5.0 * freq + self.phase * dir_m + off) * 0.65 + math.sin(nx * 11.0 * freq - self.phase * 1.25 * dir_m + off) * 0.35
                pt_y = layer_y + yw * bh * amp_s * env
                if i == 0: ridge.moveTo(0, pt_y)
                else: ridge.lineTo(nx * w, pt_y)
                fill_p.lineTo(nx * w, pt_y)
            fill_p.lineTo(w, h); fill_p.closeSubpath()
            wg = QLinearGradient(0, max(0.0, layer_y - 18.0), 0, h)
            ct = lerp_color(k0, k1, 0.5); ct.setAlpha(min(190, int(alpha + 45 * self.smooth_lvl)))
            cm = QColor(k2); cm.setAlpha(int(alpha * 0.45))
            wg.setColorAt(0.0, ct); wg.setColorAt(0.42, cm); wg.setColorAt(1.0, QColor(10, 12, 18, 0))
            p.setBrush(wg); p.setPen(Qt.NoPen); p.drawPath(fill_p)
            glow_w = 5.0 + 2.0 * self.smooth_lvl
            for gw, ga, w_mix in [(glow_w, 16, 0.10), (glow_w * 0.48, 38, 0.25), (1.15, 135, 0.52)]:
                sg = QLinearGradient(0, 0, w, 0)
                for step_i, col_s in [(0.0, k0), (0.5, k1), (1.0, k2)]:
                    sc = lerp_color(col_s, QColor("#FFFFFF"), w_mix); sc.setAlpha(min(255, int(ga + 25 * self.smooth_lvl))); sg.setColorAt(step_i, sc)
                p.setBrush(Qt.NoBrush); p.setPen(QPen(QBrush(sg), gw, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.drawPath(ridge)
        bot_fade = QLinearGradient(0, h - 42, 0, h); bot_fade.setColorAt(0.0, QColor(0, 0, 0, 0)); bot_fade.setColorAt(1.0, QColor(8, 10, 14, 155))
        p.fillRect(QRectF(0, h - 42, w, 42), bot_fade); p.restore()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.skin: return
        c = self.skin["c"]; p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); w, h = self.width(), self.height()
        self._draw_aurora_cloud(p, w, h)
        p.setFont(QFont("Noto Sans", 9, QFont.Bold)); p.setPen(QColor("#334155" if QColor(c[14]).lightness() > 160 else c[6])); p.drawText(QRectF(16, 12, w - 32, 18), Qt.AlignCenter, self.skin["sub"])
        tr = QRectF(16, 36, w - 32, 38); p.setFont(QFont("Noto Sans", 19, QFont.Black)); p.setPen(QColor(0, 0, 0, 220)); p.drawText(tr.translated(0, 1.8), Qt.AlignCenter, self.main_text)
        draw_shimmer(p, tr, p.font(), self.main_text, QColor(c[5]), QColor("#FFFFFF"), self.wave_pos, Qt.AlignCenter, True)
        st_f = QFont("Noto Sans Mono", 10, QFont.Bold)
        st_w = QFontMetricsF(st_f).horizontalAdvance(self.status_text)
        led_x = (w - (18.0 + st_w)) * 0.5
        pulse = 0.35 + 0.65 * max(0.0, math.sin(self.wave_pos * math.pi))
        p.setBrush(QColor(255, 23, 68, int(255 * pulse))); p.setPen(QPen(QColor("#FF8A80"), 1.0)); p.drawEllipse(QRectF(led_x, 89, 10, 10))
        p.setFont(st_f); p.setPen(QColor(c[7])); p.drawText(QRectF(led_x + 18, 84, st_w + 12, 20), Qt.AlignLeft | Qt.AlignVCenter, self.status_text)
