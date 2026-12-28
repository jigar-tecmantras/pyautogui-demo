import tkinter as tk

FONT = "Ubuntu"  # tkinter falls back to a default font if this is missing
WHITE = "#ffffff"
FOOTER = "#f3f4f6"
TEXT = "#111827"
MUTED = "#4b5563"

# kind: (icon, icon color)
KINDS = {
    "question": ("?", "#1d4ed8"),
    "success": ("✓", "#15803d"),
    "warning": ("!", "#b45309"),
    "error": ("!", "#b91c1c"),
}


def show_dialog(heading, message, kind, ok_text="OK", cancel_text=None):
    """Show a centered popup. Returns True for the OK button, else False."""
    icon, color = KINDS[kind]
    confirmed = False

    root = tk.Tk()
    root.withdraw()  # stay hidden until it is centered
    root.title("Invoice Bot")
    root.configure(bg=WHITE)
    root.resizable(False, False)

    def close(result):
        nonlocal confirmed
        confirmed = result
        root.destroy()

    body = tk.Frame(root, bg=WHITE, padx=28, pady=26)
    body.pack(fill="both")

    badge = tk.Canvas(body, width=48, height=48, bg=WHITE, highlightthickness=0)
    badge.create_oval(2, 2, 46, 46, fill=color, outline=color)
    if icon == "✓":  # drawn, because some server fonts do not have it
        badge.create_line(14, 25, 21, 32, 35, 17, fill=WHITE, width=4)
    else:
        badge.create_text(24, 24, text=icon, fill=WHITE, font=(FONT, 20, "bold"))
    badge.grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, 20))

    tk.Label(
        body, text=heading, bg=WHITE, fg=TEXT, font=(FONT, 15, "bold"), anchor="w"
    ).grid(row=0, column=1, sticky="w")
    tk.Label(
        body, text=message, bg=WHITE, fg=MUTED, font=(FONT, 11),
        justify="left", wraplength=360, anchor="w",
    ).grid(row=1, column=1, sticky="w", pady=(8, 0))
    body.columnconfigure(1, minsize=360)

    footer = tk.Frame(root, bg=FOOTER, padx=20, pady=14)
    footer.pack(fill="x")

    def add_button(text, result, bg, fg, active_bg):
        button = tk.Button(
            footer, text=text, command=lambda: close(result),
            bg=bg, fg=fg, activebackground=active_bg, activeforeground=fg,
            font=(FONT, 11, "bold"), relief="flat", borderwidth=0,
            highlightthickness=2, highlightbackground=FOOTER,
            highlightcolor=TEXT, padx=20, pady=7, cursor="hand2",
        )
        button.bind("<Return>", lambda event: button.invoke())
        button.pack(side="right", padx=(10, 0))
        return button

    ok_button = add_button(ok_text, True, "#1d4ed8", WHITE, "#1e40af")
    if cancel_text:
        add_button(cancel_text, False, "#d1d5db", TEXT, "#9ca3af")

    root.bind("<Escape>", lambda event: close(False))
    root.protocol("WM_DELETE_WINDOW", lambda: close(False))

    root.update_idletasks()
    x = (root.winfo_screenwidth() - root.winfo_reqwidth()) // 2
    y = (root.winfo_screenheight() - root.winfo_reqheight()) // 3
    root.geometry(f"+{x}+{y}")
    root.deiconify()
    root.attributes("-topmost", True)
    ok_button.focus_force()
    root.mainloop()
    return confirmed
