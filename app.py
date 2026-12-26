# =============================================================================
# app.py  –  Team Member 4
# Tkinter chat window for the Campus Navigation Chatbot.
#
# UI features:
#   • Bubble-style chat messages (user right, bot left)
#   • Coloured route cards (Route A ⭐ highlighted in accent)
#   • Quick-action buttons: Yes / Route A–E / No
#   • Status bar showing last query state
#   • Modern dark theme with clean typography
# =============================================================================

import tkinter as tk
from tkinter import font as tkFont, filedialog
from PIL import Image, ImageTk          # Pillow – for image thumbnails
from bot import respond, respond_image

# ---------------------------------------------------------------------------
# Colour palette  –  Catppuccin Mocha-inspired dark theme
# ---------------------------------------------------------------------------
BG_MAIN     = "#1e1e2e"   # window background
BG_CHAT     = "#181825"   # chat area
BG_BOT      = "#2a2a3e"   # bot bubble
BG_USER     = "#1a3a2a"   # user bubble
BG_INPUT    = "#313244"   # input field
BG_SEND     = "#89b4fa"   # send button
BG_STATUS   = "#11111b"   # status bar
BG_BTN_YES  = "#a6e3a1"   # YES button (green)
BG_BTN_NO   = "#f38ba8"   # NO button (red)
BG_BTN_RTE  = "#cba6f7"   # Route A/B/C buttons (purple)
BG_BTN_BEST = "#f9e2af"   # Best route button (yellow)

FG_BOT      = "#cdd6f4"   # bot message text
FG_USER     = "#a6e3a1"   # user message text
FG_LABEL    = "#b4befe"   # bot label
FG_INPUT    = "#cdd6f4"   # input text
FG_BUTTON   = "#1e1e2e"   # button text
FG_STATUS   = "#585b70"   # status bar text
FG_ROUTE_A  = "#f9e2af"   # Route A highlight (gold)
FG_ROUTE    = "#cba6f7"   # Route B-E (purple)
FG_SEP      = "#45475a"   # separator

BORDER      = "#45475a"


# ---------------------------------------------------------------------------
# Main application class
# ---------------------------------------------------------------------------
class CampusBotApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Campus Navigation Bot – VTU BCS515B")
        self.root.geometry("780x640")
        self.root.minsize(600, 480)
        self.root.resizable(True, True)
        self.root.configure(bg=BG_MAIN)

        self._quick_buttons = []   # track dynamically injected quick-reply buttons
        self._thumb_refs    = []   # keep PhotoImage refs alive (avoid GC)
        self._build_ui()
        self._show_welcome()

    # -----------------------------------------------------------------------
    # Build all UI widgets
    # -----------------------------------------------------------------------
    def _build_ui(self):
        # --- Title bar ---------------------------------------------------
        hdr = tk.Frame(self.root, bg=BG_MAIN, pady=10)
        hdr.pack(fill=tk.X)

        icon_lbl = tk.Label(hdr, text="🎓", font=tkFont.Font(size=22),
                            bg=BG_MAIN, fg=FG_LABEL)
        icon_lbl.pack(side=tk.LEFT, padx=(16, 4))

        title_col = tk.Frame(hdr, bg=BG_MAIN)
        title_col.pack(side=tk.LEFT)

        tk.Label(title_col,
                 text="Campus Navigation Bot",
                 font=tkFont.Font(family="Segoe UI", size=14, weight="bold"),
                 bg=BG_MAIN, fg=FG_LABEL).pack(anchor="w")
        tk.Label(title_col,
                 text="VTU 5th Sem  ·  Artificial Intelligence  ·  BCS515B",
                 font=tkFont.Font(family="Segoe UI", size=9),
                 bg=BG_MAIN, fg=FG_SEP).pack(anchor="w")

        # Separator
        tk.Frame(self.root, height=1, bg=BORDER).pack(fill=tk.X)

        # --- Chat canvas (scrollable) ------------------------------------
        # We use a Canvas + Frame inside it so we can render custom bubbles.
        self.chat_canvas = tk.Canvas(self.root, bg=BG_CHAT,
                                     bd=0, highlightthickness=0)
        self.scrollbar   = tk.Scrollbar(self.root, orient=tk.VERTICAL,
                                        command=self.chat_canvas.yview)
        self.chat_canvas.configure(yscrollcommand=self.scrollbar.set)

        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_canvas.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # Inner frame that holds all bubble rows
        self.chat_frame = tk.Frame(self.chat_canvas, bg=BG_CHAT)
        self._canvas_window = self.chat_canvas.create_window(
            (0, 0), window=self.chat_frame, anchor="nw")

        # Keep inner frame width = canvas width
        self.chat_canvas.bind("<Configure>", self._on_canvas_resize)
        self.chat_frame.bind("<Configure>",  self._on_frame_configure)

        # Mouse-wheel scroll
        self.root.bind_all("<MouseWheel>",   self._on_mousewheel)

        # --- Quick-reply button strip (hidden until routes are shown) ----
        self.qr_frame = tk.Frame(self.root, bg=BG_MAIN, pady=4)
        # (not packed yet – shown dynamically)

        # --- Separator before input ---
        tk.Frame(self.root, height=1, bg=BORDER).pack(fill=tk.X)

        # --- Input row ---------------------------------------------------
        input_frame = tk.Frame(self.root, bg=BG_MAIN, padx=10, pady=8)
        input_frame.pack(fill=tk.X)

        self.input_var = tk.StringVar()
        self.entry = tk.Entry(
            input_frame,
            textvariable=self.input_var,
            font=tkFont.Font(family="Segoe UI", size=12),
            bg=BG_INPUT, fg=FG_INPUT,
            insertbackground=FG_INPUT,
            relief=tk.FLAT, bd=8,
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=7)
        self.entry.focus()
        self.entry.bind("<Return>", lambda e: self._send())

        # 📷 image upload button
        img_btn = tk.Button(
            input_frame,
            text="📷",
            command=self._upload_image,
            font=tkFont.Font(family="Segoe UI", size=13),
            bg=BG_INPUT, fg="#f9e2af",
            relief=tk.FLAT, padx=10, pady=5,
            cursor="hand2", activebackground="#45475a",
            bd=0,
        )
        img_btn.pack(side=tk.LEFT, padx=(6, 0))

        send_btn = tk.Button(
            input_frame,
            text="Send ▶",
            command=self._send,
            font=tkFont.Font(family="Segoe UI", size=11, weight="bold"),
            bg=BG_SEND, fg=FG_BUTTON,
            relief=tk.FLAT, padx=16, pady=7,
            cursor="hand2", activebackground="#74c7ec",
        )
        send_btn.pack(side=tk.LEFT, padx=(8, 0))

        # --- Status bar --------------------------------------------------
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(
            self.root,
            textvariable=self.status_var,
            font=tkFont.Font(family="Segoe UI", size=9),
            bg=BG_STATUS, fg=FG_STATUS,
            anchor="w", padx=12, pady=3,
        ).pack(fill=tk.X, side=tk.BOTTOM)

    # -----------------------------------------------------------------------
    # Canvas resize helpers
    # -----------------------------------------------------------------------
    def _on_canvas_resize(self, event):
        self.chat_canvas.itemconfig(self._canvas_window, width=event.width)

    def _on_frame_configure(self, event):
        self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all"))

    def _on_mousewheel(self, event):
        self.chat_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # -----------------------------------------------------------------------
    # Scroll to bottom
    # -----------------------------------------------------------------------
    def _scroll_bottom(self):
        self.root.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)

    # -----------------------------------------------------------------------
    # Add a chat bubble row
    # side = "left" (bot) or "right" (user)
    # -----------------------------------------------------------------------
    def _add_bubble(self, sender, message, side="left"):
        row = tk.Frame(self.chat_frame, bg=BG_CHAT, pady=4)
        row.pack(fill=tk.X, padx=12)

        is_bot = (side == "left")
        bg_bub = BG_BOT if is_bot else BG_USER
        fg_txt = FG_BOT if is_bot else FG_USER

        # Sender label
        lbl_text = "🤖 Bot" if is_bot else "👤 You"
        lbl_anchor = "w" if is_bot else "e"
        tk.Label(row, text=lbl_text,
                 font=tkFont.Font(family="Segoe UI", size=9, weight="bold"),
                 bg=BG_CHAT, fg=FG_LABEL,
                 anchor=lbl_anchor).pack(fill=tk.X, padx=6, pady=(2, 0))

        # Bubble frame
        bubble_outer = tk.Frame(row, bg=BG_CHAT)
        bubble_outer.pack(fill=tk.X)

        bubble = tk.Frame(bubble_outer, bg=bg_bub,
                          padx=12, pady=8,
                          highlightbackground=BORDER,
                          highlightthickness=1)

        if is_bot:
            bubble.pack(anchor="w", padx=(4, 60))
        else:
            bubble.pack(anchor="e", padx=(60, 4))

        # Parse message lines for colour-tagged route sections
        self._render_message_text(bubble, message, fg_txt)

        self._scroll_bottom()

    # -----------------------------------------------------------------------
    # Render message text with optional route-label colouring
    # -----------------------------------------------------------------------
    def _render_message_text(self, parent, message, default_fg):
        """
        Render message lines inside `parent`.
        Lines starting with "  Route A" are highlighted in gold (best route
        indicator) and lines with other route letters in purple.
        All other lines use `default_fg`.
        """
        lines = message.split("\n")
        for line in lines:
            stripped = line.lstrip()

            # Route A line (best route)
            if stripped.startswith("Route A") and "BEST" in stripped:
                fg = FG_ROUTE_A
                font_w = "bold"
            elif stripped.startswith("Route A"):
                fg = FG_ROUTE_A
                font_w = "bold"
            elif (stripped.startswith("Route B") or stripped.startswith("Route C") or
                  stripped.startswith("Route D") or stripped.startswith("Route E")):
                fg = FG_ROUTE
                font_w = "normal"
            elif stripped.startswith("💡 Suggested"):
                fg = FG_ROUTE_A
                font_w = "bold"
            elif stripped.startswith("👉"):
                fg = "#89b4fa"
                font_w = "normal"
            elif stripped.startswith("✅") or stripped.startswith("🏁"):
                fg = "#a6e3a1"
                font_w = "bold"
            elif stripped.startswith("━") or stripped.startswith("─"):
                fg = FG_SEP
                font_w = "normal"
            else:
                fg = default_fg
                font_w = "normal"

            tk.Label(
                parent,
                text=line,
                font=tkFont.Font(family="Consolas", size=10, weight=font_w),
                bg=parent["bg"],
                fg=fg,
                justify=tk.LEFT,
                anchor="w",
            ).pack(fill=tk.X, anchor="w")

    # -----------------------------------------------------------------------
    # Build / refresh quick-reply buttons below the chat area
    # -----------------------------------------------------------------------
    def _update_quick_buttons(self, routes=None):
        """
        If routes is a list of route dicts, show YES / Route A / Route B …/ NO.
        If routes is None, hide the button strip.
        """
        # Clear existing buttons
        for w in self._quick_buttons:
            w.destroy()
        self._quick_buttons.clear()

        if not routes:
            self.qr_frame.pack_forget()
            return

        # Show the strip (insert just above the input separator)
        sep = self._get_input_sep()
        if sep:
            self.qr_frame.pack(fill=tk.X, before=sep)
        else:
            self.qr_frame.pack(fill=tk.X)

        # YES (confirmed best route)
        best_label = routes[0]["label"]
        btn_yes = tk.Button(
            self.qr_frame,
            text=f"✅ Yes, Route {best_label}",
            command=lambda: self._quick_send("yes"),
            font=tkFont.Font(family="Segoe UI", size=10, weight="bold"),
            bg=BG_BTN_YES, fg=FG_BUTTON,
            relief=tk.FLAT, padx=10, pady=5,
            cursor="hand2",
        )
        btn_yes.pack(side=tk.LEFT, padx=(10, 4))
        self._quick_buttons.append(btn_yes)

        # Route A … E buttons
        for r in routes:
            lbl = r["label"]
            clr = BG_BTN_BEST if lbl == best_label else BG_BTN_RTE
            btn = tk.Button(
                self.qr_frame,
                text=f"Route {lbl}",
                command=lambda x=lbl: self._quick_send(f"Route {x}"),
                font=tkFont.Font(family="Segoe UI", size=10),
                bg=clr, fg=FG_BUTTON,
                relief=tk.FLAT, padx=8, pady=5,
                cursor="hand2",
            )
            btn.pack(side=tk.LEFT, padx=2)
            self._quick_buttons.append(btn)

        # NO button
        btn_no = tk.Button(
            self.qr_frame,
            text="❌ Cancel",
            command=lambda: self._quick_send("no"),
            font=tkFont.Font(family="Segoe UI", size=10),
            bg=BG_BTN_NO, fg=FG_BUTTON,
            relief=tk.FLAT, padx=10, pady=5,
            cursor="hand2",
        )
        btn_no.pack(side=tk.LEFT, padx=(4, 0))
        self._quick_buttons.append(btn_no)

    def _get_input_sep(self):
        """Return the separator Frame just above the input row."""
        # We stored it at build time – walk children to find it
        for child in self.root.winfo_children():
            if isinstance(child, tk.Frame) and child.winfo_height() == 1:
                return child
        return None

    def _quick_send(self, text):
        """Simulate the user typing `text` and sending it."""
        self.input_var.set(text)
        self._send()

    # -----------------------------------------------------------------------
    # Display welcome message
    # -----------------------------------------------------------------------
    def _show_welcome(self):
        welcome = respond("hello")
        self._add_bubble("Bot", welcome, side="left")

    # -----------------------------------------------------------------------
    # Image upload handler
    # -----------------------------------------------------------------------
    def _upload_image(self):
        """Open a file picker, show thumbnail bubble, let bot identify the place."""
        filetypes = [
            ("Image files", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
            ("All files",   "*.*"),
        ]
        filepath = filedialog.askopenfilename(
            title="Select a photo of your current location",
            filetypes=filetypes,
        )
        if not filepath:
            return   # user cancelled

        # --- show a thumbnail in a user bubble ---
        self._add_image_bubble(filepath)

        # --- ask the bot to identify the place ---
        self.status_var.set("Analysing image…")
        self.root.update_idletasks()

        reply = respond_image(filepath)
        self._add_bubble("Bot", reply, side="left")
        self._update_quick_buttons(None)
        self.status_var.set("Ready")

    # -----------------------------------------------------------------------
    # Add an image thumbnail bubble (user side)
    # -----------------------------------------------------------------------
    def _add_image_bubble(self, filepath):
        """Display the uploaded image as a small thumbnail on the right side."""
        import os
        row = tk.Frame(self.chat_frame, bg=BG_CHAT, pady=4)
        row.pack(fill=tk.X, padx=12)

        # Sender label
        tk.Label(row, text="👤 You",
                 font=tkFont.Font(family="Segoe UI", size=9, weight="bold"),
                 bg=BG_CHAT, fg=FG_LABEL,
                 anchor="e").pack(fill=tk.X, padx=6, pady=(2, 0))

        bubble_outer = tk.Frame(row, bg=BG_CHAT)
        bubble_outer.pack(fill=tk.X)

        bubble = tk.Frame(bubble_outer, bg=BG_USER,
                          padx=8, pady=8,
                          highlightbackground=BORDER,
                          highlightthickness=1)
        bubble.pack(anchor="e", padx=(60, 4))

        # Filename caption
        fname = os.path.basename(filepath)
        tk.Label(bubble, text=f"📷  {fname}",
                 font=tkFont.Font(family="Segoe UI", size=9, slant="italic"),
                 bg=BG_USER, fg="#89b4fa",
                 anchor="e").pack(anchor="e")

        # Thumbnail (120×90, aspect-preserved)
        try:
            img  = Image.open(filepath)
            img.thumbnail((120, 90), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self._thumb_refs.append(photo)   # prevent garbage collection
            lbl = tk.Label(bubble, image=photo, bg=BG_USER, cursor="hand2")
            lbl.pack(anchor="e", pady=(4, 0))
        except Exception:
            # Pillow not available or file unreadable – show icon only
            tk.Label(bubble, text="🖼  (image)",
                     font=tkFont.Font(family="Segoe UI", size=10),
                     bg=BG_USER, fg=FG_USER).pack(anchor="e")

        self._scroll_bottom()

    # -----------------------------------------------------------------------
    # Send handler
    # -----------------------------------------------------------------------
    def _send(self):
        user_text = self.input_var.get().strip()
        if not user_text:
            return

        self._add_bubble("You", user_text, side="right")
        self.input_var.set("")
        self.status_var.set("Thinking…")
        self.root.update_idletasks()

        reply = respond(user_text)
        self._add_bubble("Bot", reply, side="left")

        # Detect if the reply is a multi-route card → show quick buttons
        # A multi-route reply always contains "Route A" and "Route B"
        if "Route A" in reply and "Route B" in reply and "👉 Say" in reply:
            # Parse out which route labels are present
            import re
            labels = re.findall(r"Route ([A-E])\b", reply)
            # Build minimal route stub list just for button labels
            seen = []
            dummy_routes = []
            for lbl in labels:
                if lbl not in seen:
                    seen.append(lbl)
                    dummy_routes.append({"label": lbl})
            self._update_quick_buttons(dummy_routes)
        else:
            self._update_quick_buttons(None)

        self.status_var.set("Ready")

        # Disable input on goodbye
        if any(w in user_text.lower()
               for w in ("bye", "goodbye", "exit", "quit")):
            self.root.after(1500, lambda: self.entry.config(state=tk.DISABLED))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app  = CampusBotApp(root)
    root.mainloop()
