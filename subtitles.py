import sys
import os
import subprocess
import threading
import queue
import numpy as np
import tkinter as tk
from tkinter import colorchooser
from faster_whisper import WhisperModel
from transformers import MarianMTModel, MarianTokenizer

# ── Chemins ──────────────────────────────────────────────────────────────────
FFMPEG_PATH   = r"C:\twitch-stt\ffmpeg\bin\ffmpeg.exe"
NVIDIA_CUBLAS = r"c:\twitch-stt\env\lib\site-packages\nvidia\cublas\bin"
NVIDIA_CUDNN  = r"c:\twitch-stt\env\lib\site-packages\nvidia\cudnn\bin"
os.environ["PATH"] = NVIDIA_CUBLAS + ";" + NVIDIA_CUDNN + ";" + os.environ.get("PATH", "")

SAMPLE_RATE   = 16000
CHUNK_SECONDS = 5

print("Chargement Whisper large-v3...")
whisper_model = WhisperModel("large-v3", device="cuda", compute_type="float16")
print("Chargement traduction ru→fr...")
_tname = "Helsinki-NLP/opus-mt-ru-fr"
translation_tokenizer = MarianTokenizer.from_pretrained(_tname)
translation_model     = MarianMTModel.from_pretrained(_tname).to("cuda")
print("Prêt.")


# ═════════════════════════════════════════════════════════════════════════════
#  Panneau de contrôle
# ═════════════════════════════════════════════════════════════════════════════
class ControlPanel(tk.Tk):
    BG       = "#0d0d0d"
    SURFACE  = "#161616"
    BORDER   = "#2a2a2a"
    ACCENT   = "#00e5a0"
    FG       = "#f0f0f0"
    FG_DIM   = "#555555"
    FONT_UI  = ("Segoe UI", 9)
    FONT_LBL = ("Segoe UI", 8)

    def __init__(self):
        super().__init__()
        self.title("RU → FR  Sous-titres")
        self.configure(bg=self.BG)
        self.resizable(True, True)
        self.minsize(260, 300)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.active_sessions = {}
        self._build()

    # ── UI ────────────────────────────────────────────────────────────────────
    def _build(self):
        W = 300

        # En-tête
        hdr = tk.Frame(self, bg=self.BG)
        hdr.pack(fill="x", padx=20, pady=(20, 4))
        tk.Label(hdr, text="RU → FR", bg=self.BG, fg=self.ACCENT,
                 font=("Segoe UI", 18, "bold")).pack(side="left")
        tk.Label(hdr, text="sous-titres live", bg=self.BG, fg=self.FG_DIM,
                 font=("Segoe UI", 9)).pack(side="left", padx=(8, 0), pady=(6, 0))

        self._sep()

        # Chaîne
        self._lbl("Chaîne Twitch")
        row = tk.Frame(self, bg=self.BG)
        row.pack(fill="x", padx=20, pady=(2, 12))
        self.channel_var = tk.StringVar()
        self._entry(row, self.channel_var).pack(side="left", fill="x", expand=True)
        self._btn(row, "▶", self._start, accent=True, w=3).pack(side="left", padx=(6, 0))

        self._sep()

        # Sessions
        self._lbl("Sessions actives")
        self.session_frame = tk.Frame(self, bg=self.BG)
        self.session_frame.pack(fill="x", padx=20, pady=(4, 12))
        self.no_session_lbl = tk.Label(self.session_frame, text="Aucune session",
                                       bg=self.BG, fg=self.FG_DIM,
                                       font=("Segoe UI", 8, "italic"))
        self.no_session_lbl.pack(anchor="w")

        self._sep()

        # Bouton tout arrêter
        tk.Button(self, text="■  TOUT ARRÊTER",
                  command=self._stop_all,
                  bg="#1a1a1a", fg="#ff5555",
                  activebackground="#2a2a2a", activeforeground="#ff5555",
                  relief="flat", font=("Segoe UI", 9, "bold"),
                  cursor="hand2", pady=7
                  ).pack(fill="x", padx=20, pady=(0, 4))

        self._sep()

        # Taille globale
        self._lbl("Taille du texte (toutes les fenêtres)")
        self.font_size_var = tk.IntVar(value=16)
        sf = tk.Frame(self, bg=self.BG)
        sf.pack(fill="x", padx=20, pady=(2, 4))
        self.size_lbl = tk.Label(sf, text="16", bg=self.BG, fg=self.ACCENT,
                                  font=("Segoe UI", 9, "bold"), width=3)
        self.size_lbl.pack(side="right")
        s = tk.Scale(sf, from_=8, to=42, orient="horizontal",
                     variable=self.font_size_var,
                     command=self._on_size,
                     bg=self.BG, fg=self.FG, highlightthickness=0,
                     troughcolor=self.SURFACE, activebackground=self.ACCENT,
                     relief="flat", showvalue=False, sliderlength=14,
                     font=("Segoe UI", 7))
        s.pack(side="left", fill="x", expand=True)

        tk.Frame(self, bg=self.BG, height=16).pack()

    def _sep(self):
        tk.Frame(self, bg=self.BORDER, height=1).pack(fill="x", padx=20, pady=8)

    def _lbl(self, text):
        tk.Label(self, text=text.upper(), bg=self.BG, fg=self.FG_DIM,
                 font=("Segoe UI", 7, "bold"),

                 ).pack(anchor="w", padx=20)

    def _entry(self, parent, var):
        e = tk.Entry(parent, textvariable=var,
                     bg=self.SURFACE, fg=self.FG,
                     insertbackground=self.FG,
                     relief="flat", font=("Segoe UI", 10),
                     highlightthickness=1,
                     highlightcolor=self.ACCENT,
                     highlightbackground=self.BORDER)
        e.bind("<Return>", lambda _: self._start())
        return e

    def _btn(self, parent, text, cmd, accent=False, w=None):
        kw = dict(bg=self.ACCENT, fg="#000", activebackground="#00c98d",
                  activeforeground="#000") if accent else \
             dict(bg=self.SURFACE, fg=self.FG, activebackground="#222",
                  activeforeground=self.FG)
        b = tk.Button(parent, text=text, command=cmd, relief="flat",
                      font=("Segoe UI", 9, "bold"), cursor="hand2",
                      pady=5, **kw)
        if w:
            b.configure(width=w)
        return b

    # ── Actions ───────────────────────────────────────────────────────────────
    def _start(self):
        ch = self.channel_var.get().strip().lower()
        if not ch or ch in self.active_sessions:
            return
        idx = len(self.active_sessions)
        s = SubtitleSession(ch, idx, self.font_size_var.get(), self)
        self.active_sessions[ch] = s
        self._add_session_row(ch)
        self.channel_var.set("")

    def _add_session_row(self, channel):
        self.no_session_lbl.pack_forget()
        row = tk.Frame(self.session_frame, bg=self.SURFACE,
                       highlightthickness=1, highlightbackground=self.BORDER)
        row.pack(fill="x", pady=2)
        row.channel = channel

        dot = tk.Label(row, text="●", bg=self.SURFACE, fg=self.ACCENT,
                       font=("Segoe UI", 7))
        dot.pack(side="left", padx=(8, 4), pady=6)
        tk.Label(row, text=channel, bg=self.SURFACE, fg=self.FG,
                 font=("Segoe UI", 9)).pack(side="left")
        tk.Button(row, text="■ Arrêter", bg=self.SURFACE, fg="#ff5555",
                  activebackground="#1a1a1a", activeforeground="#ff5555",
                  relief="flat", font=("Segoe UI", 8), cursor="hand2",
                  command=lambda ch=channel, r=row: self._stop_channel(ch, r)
                  ).pack(side="right", padx=6)

    def _stop_all(self):
        for ch in list(self.active_sessions.keys()):
            self._stop_channel(ch)
        for w in self.session_frame.winfo_children():
            if hasattr(w, "channel"):
                w.destroy()
        self.no_session_lbl.pack(anchor="w")

    def _stop_channel(self, channel, row=None):
        if channel in self.active_sessions:
            self.active_sessions[channel].stop()
            del self.active_sessions[channel]
        if row:
            row.destroy()
        if not self.active_sessions:
            self.no_session_lbl.pack(anchor="w")

    def remove_session(self, channel):
        if channel in self.active_sessions:
            del self.active_sessions[channel]
        for w in self.session_frame.winfo_children():
            if hasattr(w, "channel") and w.channel == channel:
                w.destroy()
        if not self.active_sessions:
            self.no_session_lbl.pack(anchor="w")

    def _on_size(self, val):
        v = int(float(val))
        self.size_lbl.configure(text=str(v))
        for s in self.active_sessions.values():
            s.set_font_size(v)

    def _on_close(self):
        for s in list(self.active_sessions.values()):
            s.stop()
        self.destroy()


# ═════════════════════════════════════════════════════════════════════════════
#  Fenêtre sous-titres — redimensionnable, déplaçable
# ═════════════════════════════════════════════════════════════════════════════
class SubtitleSession:
    TEXT_COLOR = "#f0f0f0"
    BG_COLOR   = "#0a0a0a"
    HANDLE_H   = 22
    MIN_W, MIN_H = 300, 60

    def __init__(self, channel, index, font_size, cp):
        self.channel  = channel
        self.cp       = cp
        self.aq       = queue.Queue()
        self._running = True
        self.streamlink_proc = None
        self.ffmpeg_proc     = None
        self._font_size      = font_size

        # ── Toplevel ──────────────────────────────────────────────────────────
        self.win = tk.Toplevel(cp)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.93)
        self.win.configure(bg=self.BG_COLOR)

        x = 60
        y = max(40, 820 - index * 140)
        w, h = 860, 90
        self.win.geometry(f"{w}x{h}+{x}+{y}")
        self.win.minsize(self.MIN_W, self.MIN_H)

        self._build_overlay(font_size)
        self._bind_resize()

        threading.Thread(target=self._capture, daemon=True).start()
        threading.Thread(target=self._process, daemon=True).start()

    # ── Overlay UI ────────────────────────────────────────────────────────────
    def _build_overlay(self, font_size):
        # Barre de titre
        self.bar = tk.Frame(self.win, bg="#111111", height=self.HANDLE_H, cursor="fleur")
        self.bar.pack(fill="x")
        self.bar.pack_propagate(False)

        tk.Label(self.bar, text=f"  {self.channel}", bg="#111111",
                 fg="#444", font=("Segoe UI", 7)).pack(side="left", pady=3)

        # Boutons barre
        for txt, cmd, hover in [
            ("✕", self._close, "#ff5555"),
            ("⊟", self._toggle_opacity, "#888"),
        ]:
            b = tk.Label(self.bar, text=txt, bg="#111111", fg="#444",
                         font=("Segoe UI", 9), cursor="hand2", padx=6)
            b.pack(side="right")
            b.bind("<Button-1>", lambda e, c=cmd: c())
            b.bind("<Enter>",    lambda e, lbl=b, c=hover: lbl.configure(fg=c))
            b.bind("<Leave>",    lambda e, lbl=b: lbl.configure(fg="#444"))

        # Zone texte
        self.label = tk.Label(self.win, text=f"[{self.channel}]  En attente...",
                              bg=self.BG_COLOR, fg=self.TEXT_COLOR,
                              font=("Segoe UI", font_size),
                              wraplength=self.win.winfo_width() - 20,
                              justify="left", anchor="w",
                              padx=10, pady=6)
        self.label.pack(fill="both", expand=True)

        # Drag
        self.bar.bind("<ButtonPress-1>",  self._drag_start)
        self.bar.bind("<B1-Motion>",      self._drag_motion)

        # Resize handle (coin bas-droit)
        self.handle = tk.Label(self.win, text="⤡", bg="#111111", fg="#333",
                               font=("Segoe UI", 9), cursor="size_nw_se")
        self.handle.place(relx=1.0, rely=1.0, anchor="se")
        self.handle.bind("<ButtonPress-1>",  self._resize_start)
        self.handle.bind("<B1-Motion>",      self._resize_motion)

    # ── Drag ──────────────────────────────────────────────────────────────────
    def _drag_start(self, e):
        self._dx = e.x_root - self.win.winfo_x()
        self._dy = e.y_root - self.win.winfo_y()

    def _drag_motion(self, e):
        self.win.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")

    # ── Resize ────────────────────────────────────────────────────────────────
    def _bind_resize(self):
        self._rx = self._ry = 0

    def _resize_start(self, e):
        self._rx = e.x_root
        self._ry = e.y_root
        self._rw = self.win.winfo_width()
        self._rh = self.win.winfo_height()

    def _resize_motion(self, e):
        nw = max(self.MIN_W, self._rw + (e.x_root - self._rx))
        nh = max(self.MIN_H, self._rh + (e.y_root - self._ry))
        self.win.geometry(f"{nw}x{nh}")
        self.label.configure(wraplength=nw - 20)

    # ── Opacité toggle ────────────────────────────────────────────────────────
    def _toggle_opacity(self):
        cur = self.win.attributes("-alpha")
        self.win.attributes("-alpha", 0.4 if cur > 0.5 else 0.93)

    # ── Font ──────────────────────────────────────────────────────────────────
    def set_font_size(self, size):
        self._font_size = size
        self.label.configure(font=("Segoe UI", size))

    # ── Audio capture ─────────────────────────────────────────────────────────
    def _capture(self):
        url = f"https://www.twitch.tv/{self.channel}"
        sl  = ["streamlink", "--stdout", url, "best"]
        ff  = [FFMPEG_PATH, "-i", "pipe:0", "-f", "s16le",
               "-ar", str(SAMPLE_RATE), "-ac", "1", "pipe:1"]
        try:
            self.streamlink_proc = subprocess.Popen(sl, stdout=subprocess.PIPE,
                                                    stderr=subprocess.DEVNULL,
                                                    creationflags=subprocess.CREATE_NO_WINDOW)
            self.ffmpeg_proc     = subprocess.Popen(ff, stdin=self.streamlink_proc.stdout,
                                                    stdout=subprocess.PIPE,
                                                    stderr=subprocess.DEVNULL,
                                                    creationflags=subprocess.CREATE_NO_WINDOW)
            cs = SAMPLE_RATE * 2 * CHUNK_SECONDS
            while self._running:
                d = self.ffmpeg_proc.stdout.read(cs)
                if not d:
                    break
                self.aq.put(d)
        except Exception as ex:
            self._set(f"[{self.channel}]  Erreur: {ex}")

    # ── Traitement ────────────────────────────────────────────────────────────
    def _process(self):
        while self._running:
            try:
                data = self.aq.get(timeout=1)
            except queue.Empty:
                continue
            audio = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
            segs, _ = whisper_model.transcribe(audio, language="ru")
            ru = " ".join(s.text for s in segs).strip()
            if ru:
                try:
                    inp = translation_tokenizer(ru, return_tensors="pt",
                                               padding=True).to("cuda")
                    out = translation_model.generate(**inp)
                    fr  = translation_tokenizer.decode(out[0], skip_special_tokens=True)
                    self._set(f"[{self.channel}]  {fr}")
                except Exception as ex:
                    self._set(f"[{self.channel}]  Erreur traduction: {ex}")

    def _set(self, text):
        try:
            self.label.configure(text=text)
        except Exception:
            pass

    # ── Fermeture ─────────────────────────────────────────────────────────────
    def _close(self):
        self.stop()
        self.cp.remove_session(self.channel)

    def stop(self):
        self._running = False
        for p in [self.ffmpeg_proc, self.streamlink_proc]:
            if p:
                try: p.kill()
                except: pass
        try:
            self.win.destroy()
        except: pass


# ═════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = ControlPanel()
    app.mainloop()
