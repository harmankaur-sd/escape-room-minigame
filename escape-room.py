import tkinter as tk
import os
from PIL import Image, ImageTk

# ------------------------------
# GAME STATE
# ------------------------------
state = {
    "has_key": False,
    "drawer_unlocked": False,
    "note_read": False,
    "door_unlocked": False
}

# ------------------------------
# HOTSPOT COORDINATES
# (defined in ORIGINAL image coordinates)
# ------------------------------
HOTSPOTS = {
    "room": [
        ("table", 357, 628, 1034, 764),
        ("door", 918, 193, 1251, 828)
    ],
    "room_no_key": [
        ("drawer", 400, 765, 952, 901),
        ("door", 918, 193, 1251, 828)
    ],
    "table": [
        ("key", 458, 523, 864, 690)
    ],
    "drawer": [
        ("note", 528, 406, 907, 719)
    ]
}

# ------------------------------
# IMAGE FILENAMES
# ------------------------------
IMAGES = {
    "room": "room.png",
    "room_no_key": "room-no-key.png",
    "table": "table.png",
    "drawer": "drawer.png",
    "code": "code.png",
    "lock": "lock.png",
    "lock_open": "lock-open.png",
    "escaped": "escaped.png"
}


# ------------------------------
# TKINTER GAME ENGINE
# ------------------------------
class EscapeGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Escape Room")

        # -------------------------
        # BASE PATHS
        # -------------------------
        base_path = os.path.dirname(__file__)
        self.images_folder = os.path.join(base_path, "images")

        # -------------------------
        # LOAD ONE IMAGE TO GET ORIGINAL SIZE
        # -------------------------
        room_path = os.path.join(self.images_folder, IMAGES["room"])
        base_img = Image.open(room_path)
        self.base_width, self.base_height = base_img.size
        base_img.close()

        # -------------------------
        # COMPUTE SCALE TO ~70% OF SCREEN (FOR IMAGE AREA)
        # -------------------------
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()

        max_w = int(screen_w * 0.7)
        max_h = int(screen_h * 0.7)

        scale_w = max_w / self.base_width
        scale_h = max_h / self.base_height
        self.scale = min(scale_w, scale_h)

        # Final image / canvas size
        self.canvas_w = int(self.base_width * self.scale)
        self.canvas_h = int(self.base_height * self.scale)

        # Center window (only the image)
        x = (screen_w - self.canvas_w) // 2
        y = (screen_h - self.canvas_h) // 2
        root.geometry(f"{self.canvas_w}x{self.canvas_h}+{x}+{y}")

        # -------------------------
        # MAIN CANVAS
        # -------------------------
        self.canvas = tk.Canvas(root, width=self.canvas_w, height=self.canvas_h, bg="black", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # -------------------------
        # TYPEWRITER / TEXT OVERLAY STATE
        # -------------------------
        self.current_text = ""
        self.typewriter_job = None
        self.text_bg_id = None
        self.text_id = None
        self.text_box_height = 80    # height of text area at bottom
        self.text_margin = 20        # left/right margin for text

        # -------------------------
        # PRELOAD & SCALE IMAGES
        # -------------------------
        self.loaded_images = {}

        for key, filename in IMAGES.items():
            full_path = os.path.join(self.images_folder, filename)
            print("Loading:", key, "→", full_path)

            try:
                img = Image.open(full_path)
                img = img.resize((self.canvas_w, self.canvas_h), Image.Resampling.LANCZOS)
                self.loaded_images[key] = ImageTk.PhotoImage(img)
            except Exception as e:
                print("FAILED to load:", key, "Reason:", e)

        # Bind click
        self.canvas.bind("<Button-1>", self.on_click)

        # Start scene
        self.current_scene = "room"
        self.show_scene("room")

    # ---------------------------
    # TEXT OVERLAY HELPERS
    # ---------------------------
    def _ensure_text_overlay(self):
        """Create or update the bottom text rectangle and text item."""
        y0 = self.canvas_h - self.text_box_height
        y1 = self.canvas_h

        # Background rectangle
        if self.text_bg_id is None:
            self.text_bg_id = self.canvas.create_rectangle(
                0, y0, self.canvas_w, y1,
                fill="black",
                outline=""
            )
        else:
            self.canvas.coords(self.text_bg_id, 0, y0, self.canvas_w, y1)

        # Text item
        if self.text_id is None:
            self.text_id = self.canvas.create_text(
                self.text_margin,
                y0 + 10,
                anchor="nw",
                fill="white",
                font=("Arial", 18),
                width=self.canvas_w - 2 * self.text_margin,
                text=""
            )
        else:
            self.canvas.coords(self.text_id, self.text_margin, y0 + 10)
            self.canvas.itemconfig(self.text_id, width=self.canvas_w - 2 * self.text_margin)

    def type_text(self, full_text, index=0, speed=25):
        """Typewriter animation for the text drawn on the canvas."""
        if self.typewriter_job is not None:
            self.root.after_cancel(self.typewriter_job)

        # Make sure overlay exists
        self._ensure_text_overlay()

        if index > len(full_text):
            self.typewriter_job = None
            return

        partial = full_text[:index]
        self.canvas.itemconfig(self.text_id, text=partial)

        self.typewriter_job = self.root.after(
            speed,
            lambda: self.type_text(full_text, index + 1, speed)
        )

    def set_text(self, msg):
        """Set main narration text with typewriter effect."""
        self.current_text = msg
        self.type_text(msg)

    # ---------------------------
    # Display scene image + directions
    # ---------------------------
    def show_scene(self, name):
        self.current_scene = name
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.loaded_images[name])
        self.canvas.image = self.loaded_images[name]

        # Re-create overlay on top of new image
        self.text_bg_id = None
        self.text_id = None
        self._ensure_text_overlay()

        # Scene descriptions / directions
        if name == "room":
            self.set_text(
                "You wake up in a small wooden room. In front of you is the door to escape!"
            )
        elif name == "room_no_key":
            self.set_text(
                "You have a key. What can it be for?"
            )
        elif name == "table":
            self.set_text(
                "You look closely at the table. A candle flickers softly and there's a key right next to it."
            )
        elif name == "drawer":
            self.set_text(
                "You open the drawer with the key. Inside, you notice a folded note."
            )
        elif name == "code":
            self.set_text(
                "Inside the note is a 4-digit code. Maybe it fits the door lock!"
            )
        elif name == "lock":
            if state["note_read"]:
                self.set_text(
                    "Let's try the code!"
                )
            else:
                self.set_text(
                    "A heavy digital lock guards the door. You might need a clue before you can open it."
                )
        elif name == "lock_open":
            self.set_text(
                "You enter the code. The lock clicks open :)"
            )
        elif name == "escaped":
            self.set_text(
                "You have escaped! Thanks for playing <3"
            )

    # ---------------------------
    # Handle clicks
    # ---------------------------
    def on_click(self, event):
        # event.x, event.y are in CANVAS coords (scaled)
        scaled_x, scaled_y = event.x, event.y

        # Convert back to ORIGINAL image coordinate system
        x = scaled_x / self.scale
        y = scaled_y / self.scale

        # Check hotspots in original coordinates
        if self.current_scene in HOTSPOTS:
            for action, x1, y1, x2, y2 in HOTSPOTS[self.current_scene]:
                if x1 <= x <= x2 and y1 <= y <= y2:
                    self.handle_action(action)
                    return

        # --------------------------
        # FULL-SCREEN CLICK LOGIC
        # --------------------------
        if self.current_scene == "code":
            self.show_scene("room_no_key" if state["has_key"] else "room")
            return

        if self.current_scene == "lock":
            if state["note_read"]:
                # You know the code → open lock
                self.show_scene("lock_open")
            else:
                # You DON'T know the code → go back to room
                self.set_text("You tug at the lock, but without a code it won't open.")
                self.show_scene("room_no_key" if state["has_key"] else "room")
            return

        if self.current_scene == "lock_open":
            self.show_scene("escaped")
            return


        # --------------------------
        # FULL-SCREEN CLICK LOGIC
        # --------------------------
        if self.current_scene == "code":
            self.show_scene("room_no_key" if state["has_key"] else "room")
            return

        if self.current_scene == "lock":
            if state["note_read"]:
                self.show_scene("lock_open")
            else:
                # Give a little feedback if they don't know the code yet
                self.set_text("You tug at the lock, but without a code it won't open.")
            return

        if self.current_scene == "lock_open":
            self.show_scene("escaped")
            return

    # ---------------------------
    # Handle hotspot actions
    # ---------------------------
    def handle_action(self, action):
        global state

        if self.current_scene == "room":
            if action == "table":
                self.show_scene("table")
            elif action == "door":
                self.show_scene("lock")

        elif self.current_scene == "room_no_key":
            if action == "drawer":
                self.show_scene("drawer")
            elif action == "door":
                self.show_scene("lock")

        elif self.current_scene == "table":
            if action == "key":
                state["has_key"] = True
                self.set_text("You pick up the rusty key from the table.")
                self.show_scene("room_no_key")

        elif self.current_scene == "drawer":
            if action == "note":
                state["note_read"] = True
                self.set_text("You unfold the note and read the 4-digit code scribbled on it.")
                self.show_scene("code")


# ------------------------------
# RUN GAME
# ------------------------------
root = tk.Tk()
game = EscapeGame(root)
root.mainloop()
