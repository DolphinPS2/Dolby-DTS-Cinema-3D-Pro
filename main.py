#!/usr/bin/env python3
import os, sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QComboBox, QPushButton, QSystemTrayIcon, QMenu, QScrollArea
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QActionGroup, QPainter, QColor, QLinearGradient, QPixmap, QIcon, QFont, QPen
import audio_engine as eng
from themes_3d import SKINS
from ui_3d import Recess3DFrame, Bevel3DButton, VfdDisplayWidget

def make_tray_icon(skin):
    c = skin["c"]
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    grad = QLinearGradient(0, 0, 64, 64)
    grad.setColorAt(0, QColor(c[4])); grad.setColorAt(1, QColor(c[2]))
    p.setBrush(grad); p.setPen(QPen(QColor(c[5]), 2))
    p.drawRoundedRect(4, 4, 56, 56, 15, 15)
    p.setPen(QColor(c[27])); p.setFont(QFont("Noto Sans", 21, QFont.Black))
    p.drawText(pix.rect(), Qt.AlignCenter, "3D")
    p.end()
    return QIcon(pix)

class CinemaConsoleWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DOLBY & DTS CINEMA 3D PRO")
        self.setMinimumSize(1120, 680)
        self.theme_idx = eng.get_theme_idx() % len(SKINS)
        self.active_file = eng.get_state()
        self.cards = {}
        self.theme_pills = []
        self.out_btns = {}
        self.build_ui()
        self.build_tray()
        self.apply_skin(self.theme_idx, save=False)
        if self.active_file != "bypass":
            nice, _ = eng.get_profile_meta(self.active_file)
            if not eng.apply_profile(self.active_file, nice):
                self.active_file = "bypass"
                eng.apply_profile("bypass", "DIRECT AUDIO (BYPASS)")
        self.refresh_audio_ui()

    def paintEvent(self, event):
        c = SKINS[self.theme_idx]["c"]
        p = QPainter(self)
        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0.0, QColor(c[0])); grad.setColorAt(1.0, QColor(c[1]))
        p.fillRect(self.rect(), grad)

    def build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        self.vfd = VfdDisplayWidget()
        root.addWidget(self.vfd)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea, QWidget { background: transparent; border: none; }")
        scroll.setFixedHeight(40)
        pill_host = QWidget()
        pill_lay = QHBoxLayout(pill_host)
        pill_lay.setContentsMargins(2, 2, 2, 2); pill_lay.setSpacing(6)
        for i, sk in enumerate(SKINS):
            btn = QPushButton(sk["name"])
            btn.setCursor(Qt.PointingHandCursor); btn.setFixedHeight(32)
            btn.clicked.connect(lambda checked=False, idx=i: self.apply_skin(idx, save=True))
            pill_lay.addWidget(btn); self.theme_pills.append(btn)
        scroll.setWidget(pill_host)
        root.addWidget(scroll)

        self.deck = Recess3DFrame("#12151C", "#3A4252", rad=18)
        deck_lay = QVBoxLayout(self.deck)
        deck_lay.setContentsMargins(14, 14, 14, 14); deck_lay.setSpacing(10)

        p0 = eng.PROFILES[0]
        btn_bypass = Bevel3DButton(p0[0], p0[1], p0[2], p0[3], is_power=True)
        btn_bypass.clicked.connect(self.on_select_profile)
        
        bypass_lay = QHBoxLayout(btn_bypass)
        bypass_lay.setContentsMargins(0, 0, 130, 0)
        bypass_lay.addStretch()
        
        self.bypass_v_minus = QPushButton("-")
        self.bypass_v_minus.setFixedSize(28, 28)
        self.bypass_v_minus.setCursor(Qt.PointingHandCursor)
        self.bypass_v_minus.clicked.connect(lambda: self.on_step_voice(-1))
        
        self.bypass_voice = QPushButton("ГОЛОС")
        self.bypass_voice.setFixedSize(80, 28)
        self.bypass_voice.setCursor(Qt.PointingHandCursor)
        self.bypass_voice.clicked.connect(lambda: self.on_step_voice(1 if eng.get_wide_voice() == 0 else -eng.get_wide_voice()))
        
        self.bypass_v_plus = QPushButton("+")
        self.bypass_v_plus.setFixedSize(28, 28)
        self.bypass_v_plus.setCursor(Qt.PointingHandCursor)
        self.bypass_v_plus.clicked.connect(lambda: self.on_step_voice(1))
        
        bypass_lay.addWidget(self.bypass_v_minus)
        bypass_lay.addWidget(self.bypass_voice)
        bypass_lay.addWidget(self.bypass_v_plus)
        
        self.bypass_r_minus = QPushButton("-")
        self.bypass_r_minus.setFixedSize(28, 28)
        self.bypass_r_minus.setCursor(Qt.PointingHandCursor)
        self.bypass_r_minus.clicked.connect(lambda: self.on_step_rear(-1))
        self.bypass_rear = QPushButton("ТЫЛ")
        self.bypass_rear.setFixedSize(80, 28)
        self.bypass_rear.setCursor(Qt.PointingHandCursor)
        self.bypass_rear.clicked.connect(lambda: self.on_step_rear(1 if eng.get_wide_rear() == 0 else -eng.get_wide_rear()))
        self.bypass_r_plus = QPushButton("+")
        self.bypass_r_plus.setFixedSize(28, 28)
        self.bypass_r_plus.setCursor(Qt.PointingHandCursor)
        self.bypass_r_plus.clicked.connect(lambda: self.on_step_rear(1))
        
        bypass_lay.addWidget(self.bypass_r_minus)
        bypass_lay.addWidget(self.bypass_rear)
        bypass_lay.addWidget(self.bypass_r_plus)
        
        deck_lay.addWidget(btn_bypass)
        self.cards[p0[1]] = btn_bypass

        grid = QGridLayout()
        grid.setSpacing(10)
        for idx, (title, fname, desc, tag, _) in enumerate(eng.PROFILES[1:]):
            card = Bevel3DButton(title, fname, desc, tag, is_power=False)
            card.clicked.connect(self.on_select_profile)
            grid.addWidget(card, idx // 3, idx % 3)
            self.cards[fname] = card
        deck_lay.addLayout(grid)
        root.addWidget(self.deck, 1)

        bot_recess = Recess3DFrame("#12151C", "#3A4252", rad=14)
        bot_lay = QHBoxLayout(bot_recess)
        bot_lay.setContentsMargins(12, 8, 12, 8); bot_lay.setSpacing(10)
        self.combo = QComboBox()
        self.combo.addItems(eng.get_all_wavs())
        self.btn_extra = QPushButton("ВКЛЮЧИТЬ ИЗ БАЗЫ HESUVI")
        self.btn_extra.setCursor(Qt.PointingHandCursor)
        self.btn_extra.clicked.connect(lambda: self.on_select_profile(self.combo.currentText(), self.combo.currentText().replace(".wav", "").upper()))
        bot_lay.addWidget(self.combo, 1); bot_lay.addWidget(self.btn_extra)
        self.btn_v_minus = QPushButton("-")
        self.btn_v_minus.setFixedSize(32, 32)
        self.btn_v_minus.setCursor(Qt.PointingHandCursor)
        self.btn_v_minus.clicked.connect(lambda: self.on_step_voice(-1))
        self.btn_voice = QPushButton("ГОЛОС")
        self.btn_voice.setFixedSize(88, 32)
        self.btn_voice.setCursor(Qt.PointingHandCursor)
        self.btn_voice.clicked.connect(lambda: self.on_step_voice(1 if eng.get_wide_voice() == 0 else -eng.get_wide_voice()))
        self.btn_v_plus = QPushButton("+")
        self.btn_v_plus.setFixedSize(32, 32)
        self.btn_v_plus.setCursor(Qt.PointingHandCursor)
        self.btn_v_plus.clicked.connect(lambda: self.on_step_voice(1))
        bot_lay.addWidget(self.btn_v_minus)
        bot_lay.addWidget(self.btn_voice)
        bot_lay.addWidget(self.btn_v_plus)
        
        self.btn_r_minus = QPushButton("-")
        self.btn_r_minus.setFixedSize(32, 32)
        self.btn_r_minus.setCursor(Qt.PointingHandCursor)
        self.btn_r_minus.clicked.connect(lambda: self.on_step_rear(-1))
        self.btn_rear = QPushButton("ТЫЛ")
        self.btn_rear.setFixedSize(88, 32)
        self.btn_rear.setCursor(Qt.PointingHandCursor)
        self.btn_rear.clicked.connect(lambda: self.on_step_rear(1 if eng.get_wide_rear() == 0 else -eng.get_wide_rear()))
        self.btn_r_plus = QPushButton("+")
        self.btn_r_plus.setFixedSize(32, 32)
        self.btn_r_plus.setCursor(Qt.PointingHandCursor)
        self.btn_r_plus.clicked.connect(lambda: self.on_step_rear(1))
        bot_lay.addWidget(self.btn_r_minus)
        bot_lay.addWidget(self.btn_rear)
        bot_lay.addWidget(self.btn_r_plus)
        
        for m_key, m_lbl in [("auto", "АВТО"), ("headphones", "НАУШНИКИ (HDMI)"), ("speakers51", "АКУСТИКА 5.1")]:
            mb = QPushButton(m_lbl)
            mb.setCursor(Qt.PointingHandCursor)
            mb.clicked.connect(lambda checked=False, k=m_key: self.on_select_out_mode(k))
            bot_lay.addWidget(mb)
            self.out_btns[m_key] = mb
        root.addWidget(bot_recess)

    def apply_skin(self, idx, save=True):
        self.theme_idx = idx
        if save: eng.set_theme_idx(idx)
        sk = SKINS[idx]; c = sk["c"]
        self.vfd.set_skin(sk); self.deck.set_colors(c[9], c[10])
        for card in self.cards.values(): card.set_skin(sk)
        for i, btn in enumerate(self.theme_pills):
            act = (i == idx)
            bg, fg, brd = (c[26] if act else c[11]), (c[27] if act else (c[17] if QColor(c[11]).lightness() > 140 else c[6])), (c[4] if act else c[12])
            btn.setStyleSheet(f"QPushButton {{ background-color: {bg}; color: {fg}; border: 1px solid {brd}; border-radius: 10px; padding: 4px 11px; font-weight: bold; font-size: 11px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}")
        self.combo.setStyleSheet(f"QComboBox {{ background-color: {c[15]}; color: {c[17]}; border: 1px solid {c[16]}; border-radius: 8px; padding: 7px 12px; font-weight: bold; }}")
        self.btn_extra.setStyleSheet(f"QPushButton {{ background-color: {c[26]}; color: {c[27]}; border: 1px solid {c[4]}; border-radius: 8px; padding: 8px 16px; font-weight: 900; font-size: 11px; }} QPushButton:hover {{ background-color: {c[5]}; }}")
        v_lvl = eng.get_wide_voice()
        v_act = (v_lvl > 0)
        v_bg, v_fg, v_brd = (c[26] if v_act else c[11]), (c[27] if v_act else (c[17] if QColor(c[11]).lightness() > 140 else c[6])), (c[4] if v_act else c[12])
        r_lvl = eng.get_wide_rear()
        r_act = (r_lvl > 0)
        r_bg, r_fg, r_brd = (c[26] if r_act else c[11]), (c[27] if r_act else (c[17] if QColor(c[11]).lightness() > 140 else c[6])), (c[4] if r_act else c[12])
        
        if hasattr(self, "btn_rear"):
            self.btn_rear.setText(f"ТЫЛ +{r_lvl}" if r_act else "ТЫЛ")
            st_r = f"QPushButton {{ background-color: {r_bg}; color: {r_fg}; border: 1px solid {r_brd}; border-radius: 8px; padding: 0px; font-weight: 900; font-size: 10px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}"
            self.btn_rear.setStyleSheet(st_r)
            st_rpm = f"QPushButton {{ background-color: {c[11]}; color: {c[6]}; border: 1px solid {c[12]}; border-radius: 8px; padding: 0px; font-weight: 900; font-size: 11px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}"
            self.btn_r_minus.setStyleSheet(st_rpm)
            self.btn_r_plus.setStyleSheet(st_rpm)

        if hasattr(self, "bypass_voice"):
            self.bypass_voice.setText(f"ГОЛОС +{v_lvl}" if v_act else "ГОЛОС")
            self.bypass_voice.setStyleSheet(f"QPushButton {{ background-color: {v_bg}; color: {v_fg}; border: 1px solid {v_brd}; border-radius: 6px; padding: 0px; font-weight: 900; font-size: 10px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}")
            self.bypass_v_minus.setStyleSheet(f"QPushButton {{ background-color: {c[11]}; color: {c[6]}; border: 1px solid {c[12]}; border-radius: 6px; padding: 0px; font-weight: 900; font-size: 11px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}")
            self.bypass_v_plus.setStyleSheet(f"QPushButton {{ background-color: {c[11]}; color: {c[6]}; border: 1px solid {c[12]}; border-radius: 6px; padding: 0px; font-weight: 900; font-size: 11px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}")

        if hasattr(self, "bypass_rear"):
            self.bypass_rear.setText(f"ТЫЛ +{r_lvl}" if r_act else "ТЫЛ")
            self.bypass_rear.setStyleSheet(f"QPushButton {{ background-color: {r_bg}; color: {r_fg}; border: 1px solid {r_brd}; border-radius: 6px; padding: 0px; font-weight: 900; font-size: 10px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}")
            self.bypass_r_minus.setStyleSheet(f"QPushButton {{ background-color: {c[11]}; color: {c[6]}; border: 1px solid {c[12]}; border-radius: 6px; padding: 0px; font-weight: 900; font-size: 11px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}")
            self.bypass_r_plus.setStyleSheet(f"QPushButton {{ background-color: {c[11]}; color: {c[6]}; border: 1px solid {c[12]}; border-radius: 6px; padding: 0px; font-weight: 900; font-size: 11px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}")

        if hasattr(self, "btn_voice"):
            self.btn_voice.setText(f"ГОЛОС +{v_lvl}" if v_act else "ГОЛОС")
            st_v = f"QPushButton {{ background-color: {v_bg}; color: {v_fg}; border: 1px solid {v_brd}; border-radius: 8px; padding: 0px; font-weight: 900; font-size: 10px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}"
            self.btn_voice.setStyleSheet(st_v)
            st_pm = f"QPushButton {{ background-color: {c[11]}; color: {c[6]}; border: 1px solid {c[12]}; border-radius: 8px; padding: 0px; font-weight: 900; font-size: 11px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}"
            self.btn_v_minus.setStyleSheet(st_pm)
            self.btn_v_plus.setStyleSheet(st_pm)
        cur_m = eng.get_output_mode()
        for k, mb in getattr(self, "out_btns", {}).items():
            act = (k == cur_m)
            bg, fg, brd = (c[26] if act else c[11]), (c[27] if act else (c[17] if QColor(c[11]).lightness() > 140 else c[6])), (c[4] if act else c[12])
            mb.setStyleSheet(f"QPushButton {{ background-color: {bg}; color: {fg}; border: 1px solid {brd}; border-radius: 8px; padding: 8px 11px; font-weight: 900; font-size: 10px; }} QPushButton:hover {{ border: 1px solid {c[4]}; }}")
        ico = make_tray_icon(sk); self.setWindowIcon(ico)
        if hasattr(self, "tray"): self.tray.setIcon(ico)
        self.update()

    def build_tray(self):
        self.tray = QSystemTrayIcon(make_tray_icon(SKINS[self.theme_idx]), self)
        menu = QMenu()
        a_show = QAction("Открыть консоль 3D", self); a_show.triggered.connect(self.showNormal); menu.addAction(a_show)
        menu.addSeparator()
        self.tray_actions = {}
        self.tray_group = QActionGroup(self)
        self.tray_group.setExclusive(True)
        for title, fname, _, _, _ in eng.PROFILES[:7]:
            a = QAction(title, self)
            a.setCheckable(True)
            self.tray_group.addAction(a)
            a.triggered.connect(lambda checked=False, f=fname, t=title: self.on_select_profile(f, t))
            menu.addAction(a)
            self.tray_actions[fname] = (a, title)
        menu.addSeparator()
        a_quit = QAction("Выход", self); a_quit.triggered.connect(lambda: (self.vfd.stop(), QApplication.instance().quit())); menu.addAction(a_quit)
        self.tray.setContextMenu(menu)
        def _show_win():
            self.setVisible(True)
            self.setWindowState((self.windowState() & ~Qt.WindowMinimized) | Qt.WindowActive)
            self.show()
            self.raise_()
            self.activateWindow()
        a_show.triggered.disconnect()
        a_show.triggered.connect(_show_win)
        self.tray.activated.connect(lambda r: _show_win() if r != QSystemTrayIcon.Context else None)
        self.tray.show()

    def on_step_voice(self, delta):
        eng.set_wide_voice(max(0, min(5, eng.get_wide_voice() + delta)))
        self.apply_skin(self.theme_idx, save=False)
        nice, _ = eng.get_profile_meta(self.active_file)
        self.on_select_profile(self.active_file, nice)

    def on_step_rear(self, delta):
        eng.set_wide_rear(max(0, min(5, eng.get_wide_rear() + delta)))
        self.apply_skin(self.theme_idx, save=False)
        nice, _ = eng.get_profile_meta(self.active_file)
        self.on_select_profile(self.active_file, nice)

    def on_select_out_mode(self, mode):
        eng.set_output_mode(mode)
        self.apply_skin(self.theme_idx, save=False)
        nice, _ = eng.get_profile_meta(self.active_file)
        self.on_select_profile(self.active_file, nice)

    def on_select_profile(self, fname, title):
        if eng.apply_profile(fname, title):
            self.active_file = fname
            self.refresh_audio_ui()

    def refresh_audio_ui(self):
        for fname, card in self.cards.items(): card.set_active(fname == self.active_file)
        
        is_bypass = (self.active_file == "bypass")
        
        v_lvl = eng.get_wide_voice()
        v_act = (v_lvl > 0)
        if hasattr(self, "btn_voice"):
            self.btn_voice.setText(f"ГОЛОС +{v_lvl}" if v_act else "ГОЛОС")
        if hasattr(self, "bypass_voice"):
            self.bypass_voice.setText(f"ГОЛОС +{v_lvl}" if v_act else "ГОЛОС")

        r_lvl = eng.get_wide_rear()
        r_act = (r_lvl > 0)
        if hasattr(self, "btn_rear"):
            self.btn_rear.setText(f"ТЫЛ +{r_lvl}" if r_act else "ТЫЛ")
        if hasattr(self, "bypass_rear"):
            self.bypass_rear.setText(f"ТЫЛ +{r_lvl}" if r_act else "ТЫЛ")

        if hasattr(self, "btn_voice"):
            self.btn_v_minus.setEnabled(not is_bypass)
            self.btn_voice.setEnabled(not is_bypass)
            self.btn_v_plus.setEnabled(not is_bypass)
        if hasattr(self, "bypass_voice"):
            self.bypass_v_minus.setEnabled(is_bypass)
            self.bypass_voice.setEnabled(is_bypass)
            self.bypass_v_plus.setEnabled(is_bypass)
            
        if hasattr(self, "btn_rear"):
            self.btn_r_minus.setEnabled(not is_bypass)
            self.btn_rear.setEnabled(not is_bypass)
            self.btn_r_plus.setEnabled(not is_bypass)
        if hasattr(self, "bypass_rear"):
            self.bypass_r_minus.setEnabled(is_bypass)
            self.bypass_rear.setEnabled(is_bypass)
            self.bypass_r_plus.setEnabled(is_bypass)
            
        nice, wave_cfg = eng.get_profile_meta(self.active_file)
        if self.active_file == "bypass":
            _, is_51 = eng.resolve_target()
            ch_lbl = "5.1" if is_51 else "2.0"
            self.vfd.set_readout(f"DIRECT AUDIO {ch_lbl}", f"СИГНАЛ: BYPASS [{ch_lbl} ЧИСТЫЙ ВЫХОД]", wave_cfg)
        else:
            hw, is_51 = eng.resolve_target()
            tag_out = "5.1 CINEMA [6CH]" if is_51 else ("7.1 HRTF [HDMI]" if "hdmi" in hw else "7.1 HRTF [2.0]")
            self.vfd.set_readout(nice, f"СИГНАЛ: {tag_out} • [{self.active_file}]", wave_cfg)
        for fname, item in getattr(self, "tray_actions", {}).items():
            act, base_t = item if isinstance(item, tuple) else (item, item.text().lstrip("✔ ").strip())
            is_act = (fname == self.active_file)
            act.setChecked(is_act)
            act.setText(base_t)

    def closeEvent(self, event):
        event.ignore(); self.hide()

if __name__ == "__main__":
    import fcntl
    lock_file = "/tmp/dolby_cinema_3d.lock"
    lock_fp = open(lock_file, "w")
    try:
        fcntl.lockf(lock_fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except IOError:
        print("Программа уже запущена.")
        sys.exit(0)

    app = QApplication(sys.argv)
    if "SNAP" in os.environ:
        import subprocess
        if subprocess.run(["snapctl", "is-connected", "pipewire"]).returncode != 0:
            from PySide6.QtWidgets import QMessageBox
            msg = QMessageBox()
            msg.setWindowTitle("Требуется разрешение PipeWire")
            msg.setText("Для работы 5.1 / 7.1 аудиодвижка разрешите доступ к PipeWire." + chr(10)*2 + "Откройте Настройки -> Приложения -> Dolby & DTS Cinema 3D Pro и включите PipeWire, либо выполните в терминале:" + chr(10) + "sudo snap connect dolby-dts-cinema-3d:pipewire")
            btn_set = msg.addButton("Открыть настройки", QMessageBox.AcceptRole)
            btn_copy = msg.addButton("Скопировать команду", QMessageBox.ActionRole)
            msg.addButton("Закрыть", QMessageBox.RejectRole)
            msg.exec()
            if msg.clickedButton() == btn_set:
                from PySide6.QtDBus import QDBusConnection, QDBusMessage, QDBusVariant
                m = QDBusMessage.createMethodCall("org.gnome.Settings", "/org/gnome/Settings", "org.gtk.Actions", "Activate")
                m.setArguments(["launch-panel", [QDBusVariant(["applications", [QDBusVariant(["dolby-dts-cinema-3d"])]])], {}])
                QDBusConnection.sessionBus().call(m)
            elif msg.clickedButton() == btn_copy:
                QApplication.clipboard().setText("sudo snap connect dolby-dts-cinema-3d:pipewire")
    app.setQuitOnLastWindowClosed(False)
    win = CinemaConsoleWindow(); win.show()
    sys.exit(app.exec())
