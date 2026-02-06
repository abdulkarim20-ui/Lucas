import customtkinter as ctk
import os
from PIL import Image, ImageTk
import ctypes
from frontend.theme import *
from frontend.components import TabBar
from frontend.views.home_view import HomeView
from frontend.views.share_view import ShareView
from backend.logger import logger
from backend.config import config

# Configuration
theme = config.get('ui', 'theme')
ctk.set_appearance_mode(theme.capitalize())
ctk.set_default_color_theme("blue")
# Fix taskbar icon on Windows by setting a unique AppUserModelID
# This MUST be called before any windows are created to work reliably
try:
    import sys
    myappid = u'mycompany.myproduct.subproduct.version' # Set this to a unique string
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
except Exception as e:
    logger.debug(f"Failed to set AppUserModelID: {e}")

logger.info(f"Lucas application starting with {theme} theme")

class LucasApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Get window dimensions from config
        width = config.get('ui', 'window_width')
        height = config.get('ui', 'window_height')
        
        # Window Setup
        self.title("Lucas")
        self.geometry(f"{width}x{height}")
        self.minsize(800, 620)
        self.configure(fg_color=APP_BG)
        
        logger.info(f"Main window initialized: {width}x{height}") 

        # Layout Configuration
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0) # Header
        self.grid_rowconfigure(1, weight=1) # Main Content view container

        # Load Assets
        self.load_assets()

        # UI Components
        self.create_header()
        
        # View Container
        self.view_container = ctk.CTkFrame(self, fg_color="transparent")
        self.view_container.grid(row=1, column=0, sticky="nsew")
        self.view_container.grid_rowconfigure(0, weight=1)
        self.view_container.grid_columnconfigure(0, weight=1)
        
        self.views = {}
        self.init_views()
        
        # Start with Home
        self.switch_tab("Home")

    def init_views(self):
        self.views["Home"] = HomeView(self.view_container, self.icons)
        self.views["Share"] = ShareView(self.view_container, self.icons, on_back_to_home=lambda: self.switch_tab("Home"))

    def switch_tab(self, tab_name):
        # Hide all, show selected
        for name, view in self.views.items():
            if name == tab_name:
                view.grid(row=0, column=0, sticky="nsew")
            else:
                view.grid_forget()

    def create_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=GAP_LG, pady=(24, 0))

        # Pass self.switch_tab as command
        self.tab_bar = TabBar(header, self.icons, command=self.switch_tab)
        self.tab_bar.pack(side="right")

    def load_assets(self):
        image_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "frontend", "assets")
        self.icons = {}
        
        icon_names = {
            "home": "icons/home.png",
            "camera": "icons/camera.png",
            "folder": "icons/folder.png",
            "arrow_next": "icons/arrow-next.png",
            "scanner": "icons/scanner.png",
            "link": "icons/link.png",
            "share": "icons/share.png",
            "pause": "icons/pause.png",
            "resume": "icons/resume.png",
            "scanQR": "icons/scanQR.png"
        }

        for name, path in icon_names.items():
            full_path = os.path.join(image_path, path)
            if os.path.exists(full_path):
                # Load White (Default)
                img = Image.open(full_path)
                self.icons[name] = ctk.CTkImage(light_image=img, dark_image=img, size=(20, 20))
                
                # Generate Black version (Active state)
                try:
                    if img.mode == 'RGBA':
                        r, g, b, a = img.split()
                        black_img = Image.merge("RGBA", (Image.new('L', img.size, 0), Image.new('L', img.size, 0), Image.new('L', img.size, 0), a))
                        self.icons[f"{name}_black"] = ctk.CTkImage(light_image=black_img, dark_image=black_img, size=(20, 20))
                    else:
                        self.icons[f"{name}_black"] = self.icons[name] 
                except Exception as e:
                    logger.debug(f"Error creating black icon: {e}")
                    self.icons[f"{name}_black"] = self.icons[name]

            else:
                logger.warning(f"Asset not found: {full_path}")
                self.icons[name] = None
                self.icons[f"{name}_black"] = None
                
        # Special sizes
        if os.path.exists(os.path.join(image_path, "icons/camera.png")):
             self.icons["camera_large"] = ctk.CTkImage(
                 light_image=Image.open(os.path.join(image_path, "icons/camera.png")),
                 dark_image=Image.open(os.path.join(image_path, "icons/camera.png")),
                 size=(48, 48))

        if os.path.exists(os.path.join(image_path, "icons/scanner.png")):
             self.icons["scanner_large"] = ctk.CTkImage(
                 light_image=Image.open(os.path.join(image_path, "icons/scanner.png")),
                 dark_image=Image.open(os.path.join(image_path, "icons/scanner.png")),
                 size=(24, 24))

        if os.path.exists(os.path.join(image_path, "icons/image-gallery.png")):
             self.icons["gallery_placeholder"] = ctk.CTkImage(
                 light_image=Image.open(os.path.join(image_path, "icons/image-gallery.png")),
                 dark_image=Image.open(os.path.join(image_path, "icons/image-gallery.png")),
                 size=(100, 100)) 

        if os.path.exists(os.path.join(image_path, "icons/scanQR.png")):
             self.icons["scanQR_large"] = ctk.CTkImage(
                 light_image=Image.open(os.path.join(image_path, "icons/scanQR.png")),
                 dark_image=Image.open(os.path.join(image_path, "icons/scanQR.png")),
                 size=(100, 100))

        # Set Window Icon (Using PNG for higher fidelity)
        # A 10ms delay is usually enough to override the CTk default
        self.after(10, self.set_window_icon)

    def set_window_icon(self):
        try:
            image_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "frontend", "assets")
            ico_path = os.path.join(image_path, "icons/logo.ico")

            if os.path.exists(ico_path):
                # Use iconbitmap for native Windows ICO support (best for taskbar)
                self.iconbitmap(ico_path)
                logger.info("Window icon updated with ICO logo")
        except Exception as e:
            logger.warning(f"Could not set window icon: {e}")

if __name__ == "__main__":
    logger.info("="*50)
    logger.info("Lucas - Privacy-First Offline AI Utility")
    logger.info("="*50)
    app = LucasApp()
    app.mainloop()
    logger.info("Application shutdown")
