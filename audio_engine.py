import os, subprocess, time, glob, re, threading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HRIR_DIR = os.path.join(BASE_DIR, "hrir")
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", "dolby-dts-cinema-3d")
os.makedirs(CONFIG_DIR, exist_ok=True)
RUN_CONF = f"/tmp/dolby-surround-live-{os.getuid()}.conf"
PID_FILE = f"/tmp/dolby-surround-live-{os.getuid()}.pid"
STATE_FILE = os.path.join(CONFIG_DIR, "active_profile.txt")
THEME_FILE = os.path.join(CONFIG_DIR, "theme_idx.txt")
OUT_MODE_FILE = os.path.join(CONFIG_DIR, "output_mode.txt")
VOICE_FILE = os.path.join(CONFIG_DIR, "wide_voice.txt")
REAR_FILE = os.path.join(CONFIG_DIR, "wide_rear.txt")

PROFILES = [
    ("DIRECT AUDIO (BYPASS)", "bypass", "Чистый оригинальный звук без цифровой обработки", "DIRECT", ("#475569", "#334155", 0.25)),
    ("Dolby Atmos", "atmos.wav", "Точный 3D-объём и чёткие диалоги без лишнего эха", "DOLBY", ("#00E5FF", "#2979FF", 1.0)),
    ("Dolby Home Theater v4", "dht.wav", "Глубокий бархатный бас и акустика большого кинозала", "DOLBY", ("#FF4081", "#7C4DFF", 1.2)),
    ("Dolby Headphone+", "dh+.wav", "Классический объёмный звук для любых наушников", "DOLBY", ("#40C4FF", "#00B0FF", 0.9)),
    ("DTS Headphone:X", "dtshx.wav", "Широкая игровая и кинотеатральная панорама", "DTS", ("#FF9100", "#FF3D00", 1.15)),
    ("Windows Sonic", "sonic.wav", "Мягкий пространственный звук на каждый день", "SONIC", ("#00E676", "#1DE9B6", 0.85)),
    ("Creative CMSS-3D Game", "cmss_game.wav", "Легендарный игровой алгоритм позиционирования шагов", "GAME", ("#76FF03", "#00E5FF", 1.25)),
    ("Creative SBX Surround", "sbx100.wav", "Фирменный объём Sound Blaster с плотной серединой", "CREATIVE", ("#FFEA00", "#FF9100", 1.1)),
    ("Sennheiser GSX+", "gsx+.wav", "Студийная бинауральная сцена с высокой детализацией", "STUDIO", ("#18FFFF", "#00B8D4", 0.95)),
    ("Waves Nx", "waves.wav", "Эффект реальных студийных мониторов в комнате", "WAVES", ("#E040FB", "#651FFF", 1.0)),
    ("OpenAL 3D HRTF", "oal+++.wav", "Максимальное расширение трёхмерной звуковой сферы", "3D HRTF", ("#69F0AE", "#00BFA5", 1.15)),
    ("Razer Surround Pro", "razer.wav", "Акцент на спецэффекты и динамику в экшен-играх", "RAZER", ("#00E676", "#64DD17", 1.2)),
    ("Nahimic 3D Audio", "nahimic.wav", "Чистый вокал и глубокое погружение в атмосферу", "NAHIMIC", ("#448AFF", "#536DFE", 1.0)),
]

def _read_f(path, default):
    try:
        if os.path.exists(path):
            with open(path) as f: return f.read().strip() or default
    except Exception: pass
    return default

def _write_f(path, val):
    try:
        with open(path, "w") as f: f.write(str(val))
    except Exception: pass

def get_state(): return _read_f(STATE_FILE, "bypass")
def get_theme_idx():
    try: return int(_read_f(THEME_FILE, "0"))
    except Exception: return 0
def set_theme_idx(idx): _write_f(THEME_FILE, idx)
def get_output_mode(): return _read_f(OUT_MODE_FILE, "auto")
def set_output_mode(mode): _write_f(OUT_MODE_FILE, mode)
def get_wide_voice():
    try: return max(0, min(5, int(_read_f(VOICE_FILE, "0"))))
    except Exception: return 0
def set_wide_voice(val): _write_f(VOICE_FILE, max(0, min(5, int(val))))
def get_wide_rear():
    try: return max(0, min(5, int(_read_f(REAR_FILE, "0"))))
    except Exception: return 0
def set_wide_rear(val): _write_f(REAR_FILE, max(0, min(5, int(val))))

def get_profile_meta(fname):
    for t, f, d, tag, wave in PROFILES:
        if f == fname: return t, wave
    return fname.replace(".wav", "").upper(), ("#2DD4BF", "#0284C7", 1.0)

def get_all_wavs():
    return sorted([f for f in os.listdir(HRIR_DIR) if f.endswith(".wav") and f != "none.wav"]) if os.path.isdir(HRIR_DIR) else []

def _scan_sinks():
    out = subprocess.run(["pactl", "list", "short", "sinks"], capture_output=True, text=True).stdout
    def_s = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True).stdout.strip()
    sinks = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and "dolby_surround" not in parts[1]:
            ch = 6 if "6ch" in line else (8 if "8ch" in line else 2)
            sinks.append({"name": parts[1], "ch": ch, "run": "RUNNING" in line, "default": parts[1] == def_s, "hdmi": "hdmi" in parts[1]})
    return sinks

def resolve_target(mode=None):
    mode = mode or get_output_mode()
    sinks = _scan_sinks()
    if not sinks: return "", False
    if mode == "headphones":
        for s in sinks:
            if s["hdmi"]: return s["name"], False
        for s in sinks:
            if s["ch"] == 2: return s["name"], False
        return sinks[0]["name"], False
    if mode == "speakers51":
        for s in sinks:
            if not s["hdmi"] and s["ch"] >= 6: return s["name"], True
        for s in sinks:
            if not s["hdmi"]: return s["name"], True
        return sinks[0]["name"], True
    # mode == "auto"
    for s in sinks:
        if s["default"]: return s["name"], (s["ch"] >= 6)
    for s in sinks:
        if s["run"]: return s["name"], (s["ch"] >= 6)
    for s in sinks:
        if not s["hdmi"]: return s["name"], (s["ch"] >= 6)
    return sinks[0]["name"], (sinks[0]["ch"] >= 6)

def _move_all_inputs(target_sink):
    if not target_sink: return
    out = subprocess.run(["pactl", "list", "short", "sink-inputs"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if line.strip():
            subprocess.run(["pactl", "move-sink-input", line.split()[0], target_sink], stderr=subprocess.DEVNULL)

def _stop_live_filter():
    for path in glob.glob(os.path.expanduser("~/.config/pipewire/pipewire.conf.d/*dolby*")):
        try: os.remove(path)
        except Exception: pass
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE) as f: os.kill(int(f.read().strip()), 15)
        except Exception: pass
        try: os.remove(PID_FILE)
        except Exception: pass
    for attempt in range(8):
        pids = []
        for cmdf in glob.glob("/proc/[0-9]*/cmdline"):
            try:
                cmd = open(cmdf, "rb").read().decode("utf-8", "ignore").replace(chr(0), " ")
                if "dolby-surround-live" in cmd and "python" not in cmd: pids.append(int(cmdf.split("/")[2]))
            except Exception: pass
        if not pids: break
        for pid in pids:
            try: os.kill(pid, 9 if attempt >= 3 else 15)
            except Exception: pass
        time.sleep(0.05)

def apply_profile(fname, title):
    hw, is_51 = resolve_target()
    if fname == "bypass" and get_wide_voice() == 0:
        if hw:
            subprocess.run(["pactl", "set-default-sink", hw], stderr=subprocess.DEVNULL)
            _move_all_inputs(hw)
        _stop_live_filter()
        _write_f(STATE_FILE, fname)
        return True
    old_pids = []
    for cmdf in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            cmd = open(cmdf, "rb").read().decode("utf-8", "ignore").replace(chr(0), " ")
            if "dolby-surround-live" in cmd and "python" not in cmd:
                old_pids.append(int(cmdf.split("/")[2]))
        except Exception: pass
    uid = str(int(time.time() * 1000))[-6:]
    sink_name = f"effect_input.dolby_surround_{uid}"
    conf_path = f"/tmp/dolby-surround-live-{uid}.conf"
    q, sp, nl = chr(34), chr(32) * 20, chr(10)
    tgt_str = f"target.object = {q}{hw}{q} node.dont-reconnect = true" if hw else ""
    if is_51:
        dsp_map = {
            "atmos.wav":     (1.12, 1.30, 1.20,  2.5,  1.5,  2.5, 0.010),
            "dht.wav":       (1.12, 1.45, 1.22,  5.0,  0.5,  1.5, 0.014),
            "dh+.wav":       (1.12, 1.20, 1.25,  2.0,  2.0,  1.0, 0.016),
            "dtshx.wav":     (1.12, 1.25, 1.40,  3.0,  1.5,  4.0, 0.012),
            "sonic.wav":     (1.12, 1.10, 1.15,  1.0,  1.5,  1.0, 0.006),
            "cmss_game.wav": (1.12, 0.95, 1.38, -1.5,  4.5,  3.5, 0.008),
            "sbx100.wav":    (1.12, 1.35, 1.25,  4.5,  2.0,  3.5, 0.011),
            "gsx+.wav":      (1.12, 1.05, 1.18,  0.5,  2.5,  2.5, 0.005),
            "waves.wav":     (1.12, 1.15, 1.15,  1.5,  3.0,  1.5, 0.004),
            "oal+++.wav":    (1.12, 1.25, 1.42,  2.5,  1.0,  3.0, 0.018),
            "razer.wav":     (1.12, 1.50, 1.38,  5.5,  1.0,  3.5, 0.013),
            "nahimic.wav":   (1.12, 1.15, 1.18,  1.0,  4.5,  2.5, 0.009),
        }
        if fname == "bypass":
            dsp_map["bypass"] = (1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0)
        g_fc, g_lfe, g_sur, l_db, m_db, h_db, s_del = dsp_map.get(fname, (1.12, 1.25, 1.20, 2.5, 1.5, 2.0, 0.010))
        
        # Усиление тылов (RL/RR) по кнопке ТЫЛ (0 = 1.0, 5 = 2.0)
        rear_lvl = get_wide_rear()
        if rear_lvl > 0:
            g_sur *= (1.0, 1.2, 1.4, 1.6, 1.8, 2.0)[rear_lvl]
        chs = [("FL", 1.0), ("FR", 1.0), ("FC", g_fc), ("LFE", g_lfe), ("RL", g_sur), ("RR", g_sur)]
        n_lines, l_lines, in_list = [], [], []
        for c, g in chs:
            n_lines.append(f"{sp}{{ type = builtin label = linear name = g_{c} control = {{ Mult = {g} }} }}")
            in_list.append(f"{q}g_{c}:In{q}")
            if c == "LFE":
                n_lines.append(f"{sp}{{ type = builtin label = bq_lowshelf name = eqL_{c} control = {{ freq = 75.0 q = 0.7 gain = {l_db} }} }}")
                l_lines.append(f"{sp}{{ output = {q}g_{c}:Out{q} input = {q}eqL_{c}:In{q} }}")
            elif c == "FC":
                n_lines.append(f"{sp}{{ type = builtin label = bq_lowshelf name = eqL_{c} control = {{ freq = 130.0 q = 0.7 gain = {min(0.0, l_db - 2.0)} }} }}")
                n_lines.append(f"{sp}{{ type = builtin label = bq_peaking name = eqM_{c} control = {{ freq = 2800.0 q = 1.0 gain = {m_db} }} }}")
                n_lines.append(f"{sp}{{ type = builtin label = bq_highshelf name = eqH_{c} control = {{ freq = 7000.0 q = 0.7 gain = {h_db + 1.0} }} }}")
                l_lines.append(f"{sp}{{ output = {q}g_{c}:Out{q} input = {q}eqL_{c}:In{q} }}")
                l_lines.append(f"{sp}{{ output = {q}eqL_{c}:Out{q} input = {q}eqM_{c}:In{q} }}")
                l_lines.append(f"{sp}{{ output = {q}eqM_{c}:Out{q} input = {q}eqH_{c}:In{q} }}")
            else:
                n_lines.append(f"{sp}{{ type = builtin label = bq_lowshelf name = eqL_{c} control = {{ freq = 110.0 q = 0.7 gain = {l_db} }} }}")
                n_lines.append(f"{sp}{{ type = builtin label = bq_peaking name = eqM_{c} control = {{ freq = 2500.0 q = 1.1 gain = {m_db} }} }}")
                n_lines.append(f"{sp}{{ type = builtin label = bq_highshelf name = eqH_{c} control = {{ freq = 7500.0 q = 0.7 gain = {h_db} }} }}")
                l_lines.append(f"{sp}{{ output = {q}g_{c}:Out{q} input = {q}eqL_{c}:In{q} }}")
                l_lines.append(f"{sp}{{ output = {q}eqL_{c}:Out{q} input = {q}eqM_{c}:In{q} }}")
                l_lines.append(f"{sp}{{ output = {q}eqM_{c}:Out{q} input = {q}eqH_{c}:In{q} }}")
                if c in ("RL", "RR"):
                    n_lines.append(f"{sp}{{ type = builtin label = delay name = dly_{c} config = {{ max-delay = 0.05 delay = {s_del} }} }}")
                    l_lines.append(f"{sp}{{ output = {q}eqH_{c}:Out{q} input = {q}dly_{c}:In{q} }}")
        in_str = " ".join(in_list)
        v_lvl = get_wide_voice()
        if v_lvl > 0:
            spr = (0.0, 0.04, 0.08, 0.13, 0.18, 0.25)[v_lvl]
            n_lines += [f"{sp}{{ type = builtin label = copy name = fc_split }}", f"{sp}{{ type = builtin label = linear name = fc_c control = {{ Mult = 1.0 }} }}", f"{sp}{{ type = builtin label = linear name = fc_l control = {{ Mult = 1.0 }} }}", f"{sp}{{ type = builtin label = linear name = fc_r control = {{ Mult = 1.0 }} }}", f"{sp}{{ type = builtin label = delay name = fc_dly_l config = {{ max-delay = 0.02 delay = 0.005 }} }}", f"{sp}{{ type = builtin label = delay name = fc_dly_r config = {{ max-delay = 0.02 delay = 0.005 }} }}", f"{sp}{{ type = builtin label = mixer name = m_FL control = {{ {q}Gain 1{q} = 1.0 {q}Gain 2{q} = {spr} }} }}", f"{sp}{{ type = builtin label = mixer name = m_FR control = {{ {q}Gain 1{q} = 1.0 {q}Gain 2{q} = {spr} }} }}"]
            l_lines += [f"{sp}{{ output = {q}eqH_FC:Out{q} input = {q}fc_split:In{q} }}", f"{sp}{{ output = {q}fc_split:Out{q} input = {q}fc_c:In{q} }}", f"{sp}{{ output = {q}fc_split:Out{q} input = {q}fc_l:In{q} }}", f"{sp}{{ output = {q}fc_split:Out{q} input = {q}fc_r:In{q} }}", f"{sp}{{ output = {q}fc_l:Out{q} input = {q}fc_dly_l:In{q} }}", f"{sp}{{ output = {q}fc_r:Out{q} input = {q}fc_dly_r:In{q} }}", f"{sp}{{ output = {q}eqH_FL:Out{q} input = {q}m_FL:In 1{q} }}", f"{sp}{{ output = {q}fc_dly_l:Out{q} input = {q}m_FL:In 2{q} }}", f"{sp}{{ output = {q}eqH_FR:Out{q} input = {q}m_FR:In 1{q} }}", f"{sp}{{ output = {q}fc_dly_r:Out{q} input = {q}m_FR:In 2{q} }}"]
            out_str = f"{q}m_FL:Out{q} {q}m_FR:Out{q} {q}fc_c:Out{q} {q}eqL_LFE:Out{q} {q}dly_RL:Out{q} {q}dly_RR:Out{q}"
        else:
            out_str = f"{q}eqH_FL:Out{q} {q}eqH_FR:Out{q} {q}eqH_FC:Out{q} {q}eqL_LFE:Out{q} {q}dly_RL:Out{q} {q}dly_RR:Out{q}"
        conf = nl.join(["context.properties = { log.level = 0 }", "context.spa-libs = { audio.convert.* = audioconvert/libspa-audioconvert support.* = support/libspa-support }", "context.modules = [", "    { name = libpipewire-module-rt flags = [ ifexists nofail ] }", "    { name = libpipewire-module-protocol-native }", "    { name = libpipewire-module-client-node }", "    { name = libpipewire-module-adapter }", "    { name = libpipewire-module-filter-chain", "        args = {", f"            node.description = {q}{title} (5.1 Cinema){q}", f"            media.name       = {q}{title} (5.1 Cinema){q}", "            filter.graph = { nodes = [", nl.join(n_lines), "            ] links = [", nl.join(l_lines), f"            ] inputs = [ {in_str} ] outputs = [ {out_str} ] }}", f"            capture.props = {{ node.name = {q}{sink_name}{q} media.class = Audio/Sink priority.session = 2000 audio.channels = 6 audio.position = [ FL FR FC LFE RL RR ] channelmix.upmix = true channelmix.upmix-method = psd channelmix.lfe-cutoff = 120 channelmix.fc-cutoff = 12000 }}", f"            playback.props = {{ node.name = {q}effect_output.dolby_{uid}{q} {tgt_str} audio.channels = 6 audio.position = [ FL FR FC LFE RL RR ] }}", "        }", "    }", "]"]) + nl
    else:
        wav = os.path.join(HRIR_DIR, fname)
        if not os.path.exists(wav): return False
        ch_map = [("FL_L",0),("FL_R",1),("SL_L",2),("SL_R",3),("RL_L",4),("RL_R",5),("FC_L",6),("FR_R",7),("FR_L",8),("SR_R",9),("SR_L",10),("RR_R",11),("RR_L",12),("FC_R",13)]
        n_lines = [f"{sp}{{ type = builtin label = copy name = copy{c} }}" for c in ["FL","FR","FC","RL","RR","SL","SR","LFE"]]
        for n, ch in ch_map: n_lines.append(f"{sp}{{ type = builtin label = convolver name = conv{n} config = {{ filename = {q}{wav}{q} channel = {ch} }} }}")
        n_lines += [f"{sp}{{ type = builtin label = convolver name = convLFE_L config = {{ filename = {q}{wav}{q} channel = 6 }} }}", f"{sp}{{ type = builtin label = convolver name = convLFE_R config = {{ filename = {q}{wav}{q} channel = 13 }} }}", f"{sp}{{ type = builtin label = mixer name = mixL }}", f"{sp}{{ type = builtin label = mixer name = mixR }}"]
        l_lines = [f"{sp}{{ output = {q}copy{n.split(chr(95))[0]}:Out{q} input = {q}conv{n}:In{q} }}" for n, _ in ch_map] + [f"{sp}{{ output = {q}copyLFE:Out{q} input = {q}convLFE_L:In{q} }}", f"{sp}{{ output = {q}copyLFE:Out{q} input = {q}convLFE_R:In{q} }}"]
        for i, c in enumerate(["FL","SL","RL","FC","FR","SR","RR","LFE"]): l_lines.append(f"{sp}{{ output = {q}conv{c}_L:Out{q} input = {q}mixL:In {i+1}{q} }}")
        for i, c in enumerate(["FR","SR","RR","FC","FL","SL","RL","LFE"]): l_lines.append(f"{sp}{{ output = {q}conv{c}_R:Out{q} input = {q}mixR:In {i+1}{q} }}")
        v_lvl = get_wide_voice()
        if v_lvl > 0:
            spr = (0.0, 0.04, 0.08, 0.13, 0.18, 0.25)[v_lvl]
            n_lines += [f"{sp}{{ type = builtin label = copy name = fc_split }}", f"{sp}{{ type = builtin label = linear name = fc_c control = {{ Mult = 1.0 }} }}", f"{sp}{{ type = builtin label = linear name = fc_l control = {{ Mult = 1.0 }} }}", f"{sp}{{ type = builtin label = linear name = fc_r control = {{ Mult = 1.0 }} }}", f"{sp}{{ type = builtin label = delay name = fc_dly_l config = {{ max-delay = 0.02 delay = 0.005 }} }}", f"{sp}{{ type = builtin label = delay name = fc_dly_r config = {{ max-delay = 0.02 delay = 0.005 }} }}", f"{sp}{{ type = builtin label = mixer name = m_FL control = {{ {q}Gain 1{q} = 1.0 {q}Gain 2{q} = {spr} }} }}", f"{sp}{{ type = builtin label = mixer name = m_FR control = {{ {q}Gain 1{q} = 1.0 {q}Gain 2{q} = {spr} }} }}"]
            l_lines = [l for l in l_lines if "copyFL:Out" not in l and "copyFR:Out" not in l and "copyFC:Out" not in l]
            l_lines += [f"{sp}{{ output = {q}copyFC:Out{q} input = {q}fc_split:In{q} }}", f"{sp}{{ output = {q}fc_split:Out{q} input = {q}fc_c:In{q} }}", f"{sp}{{ output = {q}fc_split:Out{q} input = {q}fc_l:In{q} }}", f"{sp}{{ output = {q}fc_split:Out{q} input = {q}fc_r:In{q} }}", f"{sp}{{ output = {q}fc_l:Out{q} input = {q}fc_dly_l:In{q} }}", f"{sp}{{ output = {q}fc_r:Out{q} input = {q}fc_dly_r:In{q} }}", f"{sp}{{ output = {q}copyFL:Out{q} input = {q}m_FL:In 1{q} }}", f"{sp}{{ output = {q}fc_dly_l:Out{q} input = {q}m_FL:In 2{q} }}", f"{sp}{{ output = {q}copyFR:Out{q} input = {q}m_FR:In 1{q} }}", f"{sp}{{ output = {q}fc_dly_r:Out{q} input = {q}m_FR:In 2{q} }}", f"{sp}{{ output = {q}m_FL:Out{q} input = {q}convFL_L:In{q} }}", f"{sp}{{ output = {q}m_FL:Out{q} input = {q}convFL_R:In{q} }}", f"{sp}{{ output = {q}m_FR:Out{q} input = {q}convFR_L:In{q} }}", f"{sp}{{ output = {q}m_FR:Out{q} input = {q}convFR_R:In{q} }}", f"{sp}{{ output = {q}fc_c:Out{q} input = {q}convFC_L:In{q} }}", f"{sp}{{ output = {q}fc_c:Out{q} input = {q}convFC_R:In{q} }}"]
        in_str = " ".join([f"{q}copy{c}:In{q}" for c in ["FL","FR","FC","LFE","RL","RR","SL","SR"]])
        conf = nl.join(["context.properties = { log.level = 0 }", "context.spa-libs = { audio.convert.* = audioconvert/libspa-audioconvert support.* = support/libspa-support }", "context.modules = [", "    { name = libpipewire-module-rt flags = [ ifexists nofail ] }", "    { name = libpipewire-module-protocol-native }", "    { name = libpipewire-module-client-node }", "    { name = libpipewire-module-adapter }", "    { name = libpipewire-module-filter-chain", "        args = {", f"            node.description = {q}{title} (7.1 HRTF){q}", f"            media.name       = {q}{title} (7.1 HRTF){q}", "            filter.graph = { nodes = [", nl.join(n_lines), "            ] links = [", nl.join(l_lines), f"            ] inputs = [ {in_str} ] outputs = [ {q}mixL:Out{q} {q}mixR:Out{q} ] }}", f"            capture.props = {{ node.name = {q}{sink_name}{q} media.class = Audio/Sink priority.session = 2000 audio.channels = 8 audio.position = [ FL FR FC LFE RL RR SL SR ] }}", f"            playback.props = {{ node.name = {q}effect_output.dolby_{uid}{q} {tgt_str} audio.channels = 2 audio.position = [ FL FR ] }}", "        }", "    }", "]"]) + nl
    with open(conf_path, "w") as f: f.write(conf)
    proc = subprocess.Popen(["pipewire", "-c", conf_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(PID_FILE, "w") as f: f.write(str(proc.pid))
    for _ in range(25):
        if sink_name in subprocess.run(["pactl", "list", "short", "sinks"], capture_output=True, text=True).stdout: break
        time.sleep(0.04)
    subprocess.run(["pactl", "set-default-sink", sink_name], stderr=subprocess.DEVNULL)
    _move_all_inputs(sink_name)
    if hw:
        for line in subprocess.run(["pactl", "list", "short", "sink-inputs"], capture_output=True, text=True).stdout.splitlines():
            if "Dolby" in line or "dolby" in line or "filter-chain" in line:
                subprocess.run(["pactl", "move-sink-input", line.split()[0], hw], stderr=subprocess.DEVNULL)
    def _delayed_cleanup(pids, keep_conf):
        for pid in pids:
            try: os.kill(pid, 15)
            except Exception: pass
        for old_c in glob.glob("/tmp/dolby-surround-live-*.conf"):
            if old_c != keep_conf:
                try: os.remove(old_c)
                except Exception: pass
    threading.Timer(0.8, _delayed_cleanup, args=(old_pids, conf_path)).start()
    _write_f(STATE_FILE, fname)
    return True
