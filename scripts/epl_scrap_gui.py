#!/usr/bin/env python3
"""
gui.py — Premier League · Data Pipeline
A slim, modern front-end for epl_scrap.py

Requires:  pip install customtkinter selenium undetected-chromedriver pandas requests lxml
Place this file next to epl_scrap.py and run:  python gui.py
"""
from __future__ import annotations

import logging
import queue
import threading
import time
import tkinter as tk
from pathlib import Path

import customtkinter as ctk
import pandas as pd

import epl_scrap as core

# ════════════════════════════════════════════════════════════════════════════
#  PREMIER LEAGUE PALETTE
# ════════════════════════════════════════════════════════════════════════════
PL_PURPLE  = "#37003c"   # the brand purple
BG         = "#120216"
PANEL      = "#1d0523"
PANEL_HI   = "#2b0a33"
PINK       = "#ff2882"   # the brand magenta
CYAN       = "#04f5ff"
GREEN      = "#00ff87"
AMBER      = "#ffd166"
RED        = "#ff5c7a"
TEXT       = "#efe4f2"
MUTED      = "#9a7fa6"
CONSOLE_BG = "#0d0110"
INK        = "#1a0020"

DISPLAY = "Bahnschrift"   # sporty condensed on Windows, auto-falls back elsewhere
BODY    = "Segoe UI"
MONO    = "Cascadia Mono"

YEARS_START = [str(y) for y in range(2017, 2027)]
YEARS_END   = [str(y) for y in range(2018, 2028)]


# ════════════════════════════════════════════════════════════════════════════
#  LOG BRIDGE  (worker thread  →  queue  →  Tk main loop)
# ════════════════════════════════════════════════════════════════════════════
class QueueLogHandler(logging.Handler):
    def __init__(self, q: queue.Queue) -> None:
        super().__init__()
        self.q = q

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
        except Exception:
            msg = record.getMessage()
        self.q.put(("log", record.levelno, msg))


# ════════════════════════════════════════════════════════════════════════════
#  APP
# ════════════════════════════════════════════════════════════════════════════
class PipelineApp(ctk.CTk):
    def __init__(self) -> None:
        ctk.set_appearance_mode("dark")
        super().__init__()

        self.title("Premier League · Data Pipeline")
        self.geometry("1060x680")
        self.minsize(900, 580)
        self.configure(fg_color=BG)

        self._q: queue.Queue = queue.Queue()
        self._stop = threading.Event()
        self._worker: threading.Thread | None = None
        self._strip_job = None

        self.start_var  = tk.StringVar(value="2021")
        self.end_var    = tk.StringVar(value="2026")
        self.do_fbref   = tk.BooleanVar(value=True)
        self.do_matches = tk.BooleanVar(value=True)
        self.headless   = tk.BooleanVar(value=True)

        self._build()
        self._attach_logging()
        self.after(80, self._drain_queue)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ────────────────────────────────────────────────────────── layout
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._build_header()
        self._build_strip()
        self._build_body()

    def _build_header(self) -> None:
        hdr = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=0, height=76)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(hdr, text="⚽", font=ctk.CTkFont(size=28),
                     text_color=PINK).grid(row=0, column=0, rowspan=2, padx=(24, 14))

        ctk.CTkLabel(hdr, text="PREMIER LEAGUE",
                     font=ctk.CTkFont(DISPLAY, 21, "bold"),
                     text_color=TEXT).grid(row=0, column=1, sticky="sw", pady=(16, 0))
        ctk.CTkLabel(hdr, text="DATA PIPELINE  ·  FBref  +  football-data.co.uk",
                     font=ctk.CTkFont(BODY, 11),
                     text_color=MUTED).grid(row=1, column=1, sticky="nw")

        self.pill = ctk.CTkLabel(hdr, text="IDLE", width=84, height=26, corner_radius=13,
                                 fg_color=PANEL_HI, text_color=MUTED,
                                 font=ctk.CTkFont(DISPLAY, 11, "bold"))
        self.pill.grid(row=0, column=2, rowspan=2, padx=24)

    def _build_strip(self) -> None:
        self.strip = tk.Canvas(self, height=3, bd=0, highlightthickness=0, bg=BG)
        self.strip.grid(row=1, column=0, sticky="ew")
        self.strip.bind("<Configure>", self._queue_strip)

    def _queue_strip(self, _e=None) -> None:
        if self._strip_job:
            self.after_cancel(self._strip_job)
        self._strip_job = self.after(40, self._paint_strip)

    def _paint_strip(self) -> None:
        c, w, h = self.strip, self.strip.winfo_width(), self.strip.winfo_height()
        c.delete("all")
        if w <= 1:
            return
        r1, g1, b1 = self.winfo_rgb(PINK)
        r2, g2, b2 = self.winfo_rgb(CYAN)
        for x in range(w):
            t = x / (w - 1)
            col = "#%02x%02x%02x" % (
                int(r1 + (r2 - r1) * t) >> 8,
                int(g1 + (g2 - g1) * t) >> 8,
                int(b1 + (b2 - b1) * t) >> 8,
            )
            c.create_line(x, 0, x, h, fill=col)

    def _build_body(self) -> None:
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=2, column=0, sticky="nsew", padx=16, pady=16)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)
        self._build_sidebar(body)
        self._build_console(body)

    def _build_sidebar(self, parent) -> None:
        side = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=16, width=272)
        side.grid(row=0, column=0, sticky="nsw", padx=(0, 16))
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(9, weight=1)

        def section(text, row):
            ctk.CTkLabel(side, text=text, anchor="w",
                         font=ctk.CTkFont(DISPLAY, 10, "bold"),
                         text_color=PINK).grid(row=row, column=0, sticky="ew",
                                               padx=20, pady=(18, 6))

        def menu(parent, values, var):
            return ctk.CTkOptionMenu(
                parent, values=values, variable=var, height=34, corner_radius=9,
                fg_color=PANEL_HI, button_color=PANEL_HI, button_hover_color=PL_PURPLE,
                text_color=TEXT, dropdown_fg_color=PANEL_HI,
                dropdown_hover_color=PL_PURPLE, dropdown_text_color=TEXT,
                font=ctk.CTkFont(BODY, 12),
            )

        section("SEASONS", 0)
        row = ctk.CTkFrame(side, fg_color="transparent")
        row.grid(row=1, column=0, sticky="ew", padx=20)
        row.grid_columnconfigure((0, 2), weight=1)
        menu(row, YEARS_START, self.start_var).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(row, text="→", text_color=MUTED,
                     font=ctk.CTkFont(BODY, 13)).grid(row=0, column=1, padx=8)
        menu(row, YEARS_END, self.end_var).grid(row=0, column=2, sticky="ew")

        section("PIPELINE", 2)
        switches = [
            ("FBref team + player stats", self.do_fbref),
            ("football-data.co.uk CSVs", self.do_matches),
            ("Headless browser", self.headless),
        ]
        for i, (label, var) in enumerate(switches):
            ctk.CTkSwitch(
                side, text=label, variable=var, onvalue=True, offvalue=False,
                font=ctk.CTkFont(BODY, 12), text_color=TEXT,
                progress_color=PINK, fg_color=PANEL_HI,
                button_color=TEXT, button_hover_color=PINK, width=44,
            ).grid(row=3 + i, column=0, sticky="w", padx=20, pady=5)

        self.run_btn = ctk.CTkButton(
            side, text="RUN PIPELINE", height=46, corner_radius=11,
            fg_color=PINK, hover_color="#ff5fa2", text_color=INK,
            font=ctk.CTkFont(DISPLAY, 13, "bold"), command=self._start,
        )
        self.run_btn.grid(row=7, column=0, sticky="ew", padx=20, pady=(24, 8))

        self.stop_btn = ctk.CTkButton(
            side, text="STOP", height=36, corner_radius=11,
            fg_color="transparent", border_width=1, border_color=PANEL_HI,
            hover_color=PANEL_HI, text_color=MUTED,
            font=ctk.CTkFont(DISPLAY, 12, "bold"),
            state="disabled", command=self._request_stop,
        )
        self.stop_btn.grid(row=8, column=0, sticky="ew", padx=20, pady=(0, 20))

    def _build_console(self, parent) -> None:
        panel = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=16)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(panel, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 8))
        head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(head, text="CONSOLE", anchor="w",
                     font=ctk.CTkFont(DISPLAY, 10, "bold"),
                     text_color=PINK).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(head, text="Clear", width=62, height=24, corner_radius=8,
                      fg_color=PANEL_HI, hover_color=PL_PURPLE, text_color=MUTED,
                      font=ctk.CTkFont(BODY, 11),
                      command=self._clear_log).grid(row=0, column=1)

        holder = tk.Frame(panel, bg=CONSOLE_BG, bd=0, highlightthickness=0)
        holder.grid(row=1, column=0, sticky="nsew", padx=18)
        holder.grid_rowconfigure(0, weight=1)
        holder.grid_columnconfigure(0, weight=1)

        self.text = tk.Text(
            holder, bg=CONSOLE_BG, fg=TEXT, insertbackground=PINK,
            relief="flat", bd=0, wrap="word", padx=14, pady=12,
            font=(MONO, 11), selectbackground=PINK, selectforeground=INK,
            state="disabled", spacing1=1, spacing3=2,
        )
        self.text.grid(row=0, column=0, sticky="nsew")
        for tag, colour in (("info", "#cbb6d6"), ("warn", AMBER),
                            ("err", RED), ("ok", GREEN)):
            self.text.tag_config(tag, foreground=colour)

        sb = ctk.CTkScrollbar(holder, command=self.text.yview, width=10,
                              fg_color="transparent", button_color=PANEL_HI,
                              button_hover_color=PINK)
        sb.grid(row=0, column=1, sticky="ns", padx=(4, 0))
        self.text.configure(yscrollcommand=sb.set)

        foot = ctk.CTkFrame(panel, fg_color="transparent")
        foot.grid(row=2, column=0, sticky="ew", padx=18, pady=14)
        foot.grid_columnconfigure(0, weight=1)

        self.bar = ctk.CTkProgressBar(foot, height=6, corner_radius=3,
                                      fg_color=PANEL_HI, progress_color=PINK)
        self.bar.set(0)
        self.bar.grid(row=0, column=0, sticky="ew", padx=(0, 14))

        self.status = ctk.CTkLabel(foot, text="Ready", anchor="e", width=210,
                                   font=ctk.CTkFont(BODY, 11), text_color=MUTED)
        self.status.grid(row=0, column=1, sticky="e")

    # ────────────────────────────────────────────────────────── logging
    def _attach_logging(self) -> None:
        logger = logging.getLogger("epl")
        logger.setLevel(logging.INFO)
        logger.handlers.clear()
        h = QueueLogHandler(self._q)
        h.setFormatter(logging.Formatter("%(asctime)s  %(message)s", datefmt="%H:%M:%S"))
        logger.addHandler(h)
        logger.propagate = False

    def _drain_queue(self) -> None:
        try:
            while True:
                kind, *payload = self._q.get_nowait()
                if kind == "log":
                    level, msg = payload
                    tag = "err" if level >= logging.ERROR else \
                          "warn" if level >= logging.WARNING else "info"
                    self._write(msg, tag)
                elif kind == "status":
                    self.status.configure(text=payload[0])
                elif kind == "progress":
                    self.bar.set(payload[0])
                elif kind == "done":
                    self._finish(bool(payload[0]))
        except queue.Empty:
            pass
        self.after(80, self._drain_queue)

    def _write(self, msg: str, tag: str = "info") -> None:
        self.text.configure(state="normal")
        self.text.insert("end", msg + "\n", tag)
        if int(self.text.index("end-1c").split(".")[0]) > 4000:
            self.text.delete("1.0", "600.0")
        self.text.see("end")
        self.text.configure(state="disabled")

    def _clear_log(self) -> None:
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")

    # ────────────────────────────────────────────────────────── control
    def _start(self) -> None:
        if self._worker and self._worker.is_alive():
            return
        log = logging.getLogger("epl")
        try:
            start, end = int(self.start_var.get()), int(self.end_var.get())
        except ValueError:
            log.error("Invalid season range.")
            return
        if end <= start:
            log.error("End season must be after start season.")
            return
        if not self.do_fbref.get() and not self.do_matches.get():
            log.error("Nothing selected — enable at least one pipeline stage.")
            return

        self._stop.clear()
        self.bar.set(0)
        self._pill("RUNNING", PINK)
        self.status.configure(text="Starting…")
        self.run_btn.configure(state="disabled", fg_color=PANEL_HI, text_color=MUTED)
        self.stop_btn.configure(state="normal", border_color=PINK,
                                text_color=PINK, hover_color=PANEL_HI)

        self._worker = threading.Thread(target=self._run_pipeline,
                                        args=(start, end), daemon=True)
        self._worker.start()

    def _request_stop(self) -> None:
        self._stop.set()
        self._pill("STOPPING", AMBER)
        self.status.configure(text="Stopping after current step…")

    def _finish(self, ok: bool) -> None:
        self.run_btn.configure(state="normal", fg_color=PINK, text_color=INK)
        self.stop_btn.configure(state="disabled", border_color=PANEL_HI,
                                text_color=MUTED)
        if ok:
            self._pill("DONE", GREEN)
            self.status.configure(text="Complete")
            self.bar.set(1.0)
        else:
            self._pill("STOPPED", MUTED)
            self.status.configure(text="Stopped")

    def _pill(self, text: str, colour: str) -> None:
        self.pill.configure(text=text, fg_color=colour,
                            text_color=INK if colour != MUTED else MUTED)

    def _on_close(self) -> None:
        self._stop.set()
        self.destroy()

    # ══════════════════════════════════════════════════════════ WORKER
    def _run_pipeline(self, start: int, end: int) -> None:
        log, q = logging.getLogger("epl"), self._q
        seasons = core.seasons_between(start, end)
        ok = False

        total = 0
        if self.do_fbref.get():
            total += len(seasons) * (1 + len(core.PLAYER_TABLES_BY_DOMAIN))
        if self.do_matches.get():
            total += len(seasons)
        done = 0

        def tick(label: str) -> None:
            nonlocal done
            done += 1
            q.put(("progress", done / max(total, 1)))
            q.put(("status", label))

        try:
            log.info("Pipeline start · %s → %s  (%d seasons)",
                     seasons[0], seasons[-1], len(seasons))

            # ───────────────────────────── FBref ─────────────────────────
            if self.do_fbref.get():
                out_dir = core.DEFAULT_FBREF_DIR
                cache   = out_dir / "_cache"
                out_dir.mkdir(parents=True, exist_ok=True)
                span = f"{seasons[0][:4]}_{seasons[-1][-4:]}"

                groups = [("main", core.TEAM_TABLES, "epl_team")]
                for sub, tbls in core.PLAYER_TABLES_BY_DOMAIN.items():
                    groups.append((sub, tbls, f"epl_player_{sub}"))

                with core.FBrefScraper(headless=self.headless.get()) as scraper:
                    for g_idx, (domain, tables, prefix) in enumerate(groups):
                        if self._stop.is_set():
                            log.warning("Stop requested — halting before %s.", domain)
                            return
                        frames = {name: [] for name in tables}

                        for i, season in enumerate(seasons):
                            if self._stop.is_set():
                                log.warning("Stop requested — halting.")
                                return
                            q.put(("status", f"FBref · {domain} · {season}"))
                            log.info("[FBref/%s] %s", domain, season)
                            try:
                                res = scraper.scrape(
                                    [season], tables,
                                    sub_domain=None if domain == "main" else domain,
                                    cache_dir=cache,
                                )
                            except Exception as exc:
                                log.exception("[FBref/%s] %s failed: %s",
                                              domain, season, exc)
                                res = {}
                            for name, df in res.items():
                                frames[name].append(df)
                            tick(f"FBref · {domain} · {season}")
                            if i < len(seasons) - 1:
                                time.sleep(scraper.delay)

                        # persist the domain's combined table
                        target = out_dir / prefix
                        for name, dfs in frames.items():
                            if not dfs:
                                continue
                            df = pd.concat(dfs, ignore_index=True)
                            path = target.parent / f"{target.name}_{domain}_{name}_{span}.csv"
                            df.to_csv(path, index=False)
                            log.info("saved %s", path)

                        if g_idx < len(groups) - 1 and not self._stop.is_set():
                            time.sleep(3.0)

            # ──────────────────────── Match results ──────────────────────
            if self.do_matches.get() and not self._stop.is_set():
                downloader = core.FootballDataDownloader()
                frames: list[pd.DataFrame] = []
                for year in range(start, end):
                    if self._stop.is_set():
                        log.warning("Stop requested — halting downloads.")
                        return
                    label = core.season_label(year)
                    q.put(("status", f"Matches · {label}"))
                    frames.extend(downloader.download_season(year, core.DEFAULT_RAW_DIR))
                    tick(f"Matches · {label}")

                if frames:
                    matches = pd.concat(frames, ignore_index=True, sort=False)
                    dest = core.DEFAULT_MATCHES_PATH
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    matches.to_csv(dest, index=False)
                    log.info("saved %d matches → %s", len(matches), dest)
                else:
                    log.warning("No match CSVs were downloaded.")

            ok = not self._stop.is_set()

        except Exception:
            log.exception("Pipeline crashed.")
        finally:
            q.put(("done", ok))


# ════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    PipelineApp().mainloop()
