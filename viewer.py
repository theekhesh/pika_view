import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import os
import glob
import subprocess

class AdvancedViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("Pika View")
        self.root.geometry("1000x800")
        
        # State Variables
        self.file_list = []
        self.current_idx = -1
        self.original_img = None
        self.angle = 0
        self.zoom_level = 1.0

        self.setup_ui()

    def setup_ui(self):
        # Toolbar
        self.toolbar = tk.Frame(self.root, bg="#1e1e1e", pady=5)
        self.toolbar.pack(side=tk.TOP, fill=tk.X)

        buttons = [
            ("📂 Open", self.load_new),
            ("⬅ Prev", self.prev_img),
            ("Next ➡", self.next_img),
            ("🔄 Rotate", self.rotate_img),
            ("➕ Zoom In", lambda: self.zoom(1.2)),
            ("➖ Zoom Out", lambda: self.zoom(0.8)),
            ("🖼️ Set Background", self.set_wallpaper),
        ]

        for text, cmd in buttons:
            btn = tk.Button(self.toolbar, text=text, command=cmd, bg="#444", fg="white", relief=tk.FLAT)
            btn.pack(side=tk.LEFT, padx=5)

        # Canvas for Image
        self.canvas = tk.Canvas(self.root, bg="#2b2b2b", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

    def load_new(self):
        path = filedialog.askopenfilename(filetypes=[("Images", "*.jpg *.png *.jpeg *.webp")])
        if path:
            folder = os.path.dirname(path)
            self.file_list = sorted(glob.glob(os.path.join(folder, "*.[jp][pn]g"))) # Simple glob for jpg/png
            self.current_idx = self.file_list.index(path)
            self.display_image()

    def display_image(self):
        if not self.file_list: return
        
        # 1. Load the original file
        self.original_img = Image.open(self.file_list[self.current_idx])
        
        # 2. Calculate "Auto-Fit" zoom level
        self.auto_fit_zoom()
        self.show_transformed()

    def auto_fit_zoom(self):
        # Get dimensions of the window and the image
        self.root.update() # Ensure window size is updated
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        img_w, img_h = self.original_img.size

        # Find the ratio that fits the image within the canvas
        ratio_w = canvas_w / img_w
        ratio_h = canvas_h / img_h
        
        # Use the smaller ratio to ensure it fits entirely
        # We cap it at 1.0 so small icons don't get blurry by blowing up
        self.zoom_level = min(ratio_w, ratio_h, 1.0)

    def show_transformed(self):
        if self.original_img is None: return
        
        # 3. Apply Rotation first
        img = self.original_img.rotate(self.angle, expand=True)
        
        # 4. Apply Zoom
        w, h = img.size
        new_size = (int(w * self.zoom_level), int(h * self.zoom_level))
        
        # Prevent zero-size errors if zoomed out too far
        if new_size[0] < 1 or new_size[1] < 1: return

        img = img.resize(new_size, Image.Resampling.LANCZOS)

        self.tk_img = ImageTk.PhotoImage(img)
        self.canvas.delete("all")
        self.canvas.create_image(
            self.canvas.winfo_width()//2, 
            self.canvas.winfo_height()//2, 
            image=self.tk_img, 
            anchor=tk.CENTER
        )

    def rotate_img(self):
        self.angle = (self.angle - 90) % 360
        self.show_transformed()

    def zoom(self, factor):
        self.zoom_level *= factor
        self.show_transformed()

    def next_img(self):
        if self.file_list:
            self.current_idx = (self.current_idx + 1) % len(self.file_list)
            self.zoom_level = 1.0 # Reset zoom on change
            self.angle = 0
            self.display_image()

    def prev_img(self):
        if self.file_list:
            self.current_idx = (self.current_idx - 1) % len(self.file_list)
            self.zoom_level = 1.0
            self.angle = 0
            self.display_image()
    def set_wallpaper(self):
        if not self.file_list: 
            return
            
        file_path = os.path.abspath(self.file_list[self.current_idx])
        desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()

        try:
            if "gnome" in desktop or "unity" in desktop:
                # GNOME uses gsettings
                subprocess.run([
                    "gsettings", "set", "org.gnome.desktop.background", 
                    "picture-uri-file", f"file://{file_path}"
                ], check=True)
                # Also set for dark mode if applicable
                subprocess.run([
                    "gsettings", "set", "org.gnome.desktop.background", 
                    "picture-uri", f"file://{file_path}"
                ], check=True)
                
            elif "kde" in desktop:
                # KDE requires a short AppleScript-like JS snippet via qdbus
                script = f"""
                var allDesktops = desktops();
                for (i=0;i<allDesktops.length;i++) {{
                    d = allDesktops[i];
                    d.wallpaperPlugin = "org.kde.image";
                    d.currentConfigGroup = Array("Wallpaper", "org.kde.image", "General");
                    d.writeConfig("Image", "file://{file_path}");
                }}
                """
                subprocess.run([
                    "qdbus", "org.kde.plasmashell", "/PlasmaShell", 
                    "org.kde.PlasmaShell.evaluateScript", script
                ], check=True)

            elif "xfce" in desktop:
                # XFCE uses xfconf-query
                subprocess.run([
                    "xfconf-query", "-c", "xfce4-desktop", 
                    "-p", "/backdrop/screen0/monitor0/workspace0/last-image", 
                    "-s", file_path
                ], check=True)
            
            else:
                # Fallback for many simpler managers (i3, Openbox, etc.)
                # This requires 'feh' to be installed: sudo apt install feh
                subprocess.run(["feh", "--bg-fill", file_path], check=True)

            messagebox.showinfo("Success", "Wallpaper updated!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Could not set wallpaper: {e}\n"
                                         "Tip: Try installing 'feh' for better compatibility.")

if __name__ == "__main__":
    root = tk.Tk()
    app = AdvancedViewer(root)
    root.mainloop()
