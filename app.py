"""QR Studio: a small dark desktop app that turns URLs into QR code PNGs."""

import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
from tkinter import TclError, filedialog
from urllib.parse import urlparse

import customtkinter as ctk
import qr_gen  # installed by the qrTxtGen package
from PIL import Image, ImageTk

BLACK = "#000000"
PANEL = "#0f0f12"
BORDER = "#26262d"
TEXT = "#f4f4f5"
MUTED = "#8b8b94"
ACCENT = "#6366f1"
ACCENT_HOVER = "#4f46e5"
ERROR = "#f87171"
SUCCESS = "#4ade80"

PREVIEW_SIZE = 280
# PyInstaller unpacks bundled files into sys._MEIPASS
ICON = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))),
                    "icon.ico")


def normalize_url(text):
    """Return a full web URL, adding https:// if missing. Raise ValueError if invalid."""
    url = text.strip()
    if not url:
        raise ValueError("Enter a URL first.")
    if "://" not in url:
        url = "https://" + url
    parsed = urlparse(url)
    host = parsed.hostname or ""
    if (parsed.scheme not in ("http", "https")
            or any(c.isspace() for c in url)
            or not ("." in host or ":" in host or host == "localhost")):
        raise ValueError("That doesn't look like a web address.")
    return url


def build_qr(url):
    qr = qr_gen.make_qr(url)
    qr.box_size = 12  # qrTxtGen defaults to 1 px per module, too small for a PNG
    qr.border = 4     # standard quiet zone, so scanners read it reliably
    return qr


def unique_path(folder, url):
    """Name the file after the site, without overwriting existing files."""
    host = re.sub(r"[^A-Za-z0-9.-]+", "_", urlparse(url).hostname or "code")[:60]
    path = os.path.join(folder, f"qr_{host}.png")
    number = 2
    while os.path.exists(path):
        path = os.path.join(folder, f"qr_{host}_{number}.png")
        number += 1
    return path


def ask_folder(parent, start):
    """Open the operating system's folder picker. Return "" if cancelled."""
    title = "Choose where to save the QR code"
    if sys.platform.startswith("linux"):
        # Tk's own Linux dialog is dated, so prefer the desktop's native one.
        commands = []
        if shutil.which("zenity"):
            commands.append(["zenity", "--file-selection", "--directory",
                             f"--title={title}", f"--filename={start}{os.sep}"])
        if shutil.which("kdialog"):
            commands.append(["kdialog", "--title", title,
                             "--getexistingdirectory", start])
        for command in commands:
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.rstrip("\n")
            if result.returncode == 1:  # user pressed Cancel
                return ""
    # Windows and macOS: this is the native system dialog.
    return filedialog.askdirectory(parent=parent, title=title,
                                   initialdir=start, mustexist=True) or ""


class App(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=BLACK)
        self.title("QR Studio")
        self.set_icon()
        self.geometry("480x660")
        self.minsize(440, 640)

        self.qr = None
        self.url = None
        self.folder = os.path.expanduser("~")

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(self, text="QR Studio", text_color=TEXT,
                     font=ctk.CTkFont(size=30, weight="bold")
                     ).grid(row=0, column=0, pady=(30, 0))
        ctk.CTkLabel(self, text="Turn any link into a QR code", text_color=MUTED,
                     font=ctk.CTkFont(size=14)
                     ).grid(row=1, column=0, pady=(2, 20))

        self.entry = ctk.CTkEntry(
            self, placeholder_text="https://example.com", height=46,
            corner_radius=12, fg_color=PANEL, border_color=BORDER,
            text_color=TEXT, font=ctk.CTkFont(size=14))
        self.entry.grid(row=2, column=0, sticky="ew", padx=36)
        self.entry.bind("<Return>", lambda _event: self.generate())
        self.entry.bind("<KeyRelease>", self.on_edit)

        card = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=20,
                            border_width=1, border_color=BORDER)
        card.grid(row=3, column=0, sticky="nsew", padx=36, pady=18)
        self.preview = ctk.CTkLabel(card, text="Your QR code will appear here",
                                    text_color=MUTED)
        self.preview.place(relx=0.5, rely=0.5, anchor="center")

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=4, column=0, sticky="ew", padx=36)
        buttons.grid_columnconfigure((0, 1), weight=1, uniform="buttons")
        style = dict(height=46, corner_radius=12,
                     font=ctk.CTkFont(size=14, weight="bold"))
        ctk.CTkButton(buttons, text="Generate", fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, command=self.generate, **style
                      ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.save_button = ctk.CTkButton(
            buttons, text="Save PNG…", fg_color=PANEL, hover_color=BORDER,
            border_width=1, border_color=BORDER, text_color=TEXT,
            state="disabled", command=self.save, **style)
        self.save_button.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self.status = ctk.CTkLabel(self, text="", wraplength=400, height=44,
                                   font=ctk.CTkFont(size=12))
        self.status.grid(row=5, column=0, pady=(8, 12), padx=36)

        self.after(100, self.entry.focus_set)

    def set_icon(self):
        if sys.platform == "win32":
            self.iconbitmap(ICON)
        else:
            self.icon_image = ImageTk.PhotoImage(Image.open(ICON))
            self.iconphoto(True, self.icon_image)

    def show_status(self, message, color=MUTED):
        self.status.configure(text=message, text_color=color)

    def on_edit(self, _event=None):
        """Disable saving once the text no longer matches the preview."""
        if self.url is None:
            return
        try:
            current = normalize_url(self.entry.get())
        except ValueError:
            current = None
        if current == self.url:
            self.save_button.configure(state="normal")
            self.show_status("")
        else:
            self.save_button.configure(state="disabled")
            self.show_status("URL changed. Press Generate to update.")

    def generate(self):
        try:
            url = normalize_url(self.entry.get())
        except ValueError as error:
            self.show_status(str(error), ERROR)
            return
        try:
            qr = build_qr(url)
        except Exception:  # the qrcode library raises when data exceeds capacity
            self.show_status("That URL is too long for a QR code.", ERROR)
            return

        self.qr, self.url = qr, url
        image = qr.make_image(fill_color="black", back_color="white").get_image()
        picture = ctk.CTkImage(light_image=image.convert("RGB"),
                               size=(PREVIEW_SIZE, PREVIEW_SIZE))
        self.preview.configure(image=picture, text="")
        self.save_button.configure(state="normal")
        self.show_status(url)

    def save(self):
        if self.qr is None or self.save_button.cget("state") == "disabled":
            return
        try:
            folder = ask_folder(self, self.folder)
            if not folder:
                self.show_status("Save cancelled.")
                return
            path = os.path.normpath(unique_path(folder, self.url))
            with contextlib.redirect_stdout(io.StringIO()):  # it prints a message
                qr_gen.save_png(self.qr, path)
        except (OSError, TclError) as error:
            self.show_status(f"Couldn't save: {error}", ERROR)
            return
        self.folder = folder
        self.show_status(f"Saved to {path}", SUCCESS)


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    App().mainloop()
