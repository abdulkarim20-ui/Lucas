import customtkinter as ctk
from PIL import Image, ImageTk, ImageOps, ImageDraw
import os
import math
from frontend.theme import *
from backend.logger import logger

class StackedGallery(ctk.CTkCanvas):
    def __init__(self, master, image_paths, width=200, height=200, **kwargs):
        bg_color = kwargs.pop("bg", APP_BG)
        super().__init__(master, width=width, height=height, highlightthickness=0, bg=bg_color, **kwargs)
        
        self.target_size = (110, 150)
        self.images = []
        self.load_initial_images(image_paths)
                
        self.default_states = [
            [-8, -18, 12, 1.0], 
            [6, 18, -8, 1.0],   
            [0, 0, 0, 1.12]     
        ]
        
        self.hover_states = [
            [-14, -30, 20, 1.0], 
            [10, 30, -15, 1.0],  
            [0, 0, 0, 1.18]      
        ]
        
        self.current_states = [list(s) for s in self.default_states]
        self.target_states = self.default_states
        
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        
        self.animate()

    def load_initial_images(self, image_paths):
        self.images = []
        for path in image_paths:
            self._process_and_add_image(path)
        self._ensure_min_images()

    def add_image(self, path):
        """Add a new image to the top of the stack (shifting others down)."""
        if os.path.exists(path):
            try:
                img = Image.open(path)
                img = img.resize(self.target_size, Image.Resampling.LANCZOS)
                img = ImageOps.expand(img, border=1, fill='#2a2a2a')
                
                # Insert at end (Top of stack visually in my implementation, index 2)
                # Currently drawing loop is 0..2. current_states[2] is Top.
                # So if we append, we want it to be the new top.
                # Let's shift: Remove index 0 (Bottom), Append new.
                
                if len(self.images) >= 3:
                     self.images.pop(0) # Remove oldest/bottom
                
                self.images.append(img)
                self.draw()
            except Exception as e:
                logger.debug(f"Error adding image to gallery: {e}")

    def reset(self):
        """Clear usage and show placeholders."""
        self.images = []
        self._ensure_min_images()
        self.draw()

    def _process_and_add_image(self, path):
        if os.path.exists(path):
            img = Image.open(path)
            img = img.resize(self.target_size, Image.Resampling.LANCZOS)
            img = ImageOps.expand(img, border=1, fill='#2a2a2a')
            self.images.append(img)
        else:
            self._add_placeholder()

    def _add_placeholder(self):
        img = Image.new('RGB', self.target_size, color='#1a1a1a')
        img = ImageOps.expand(img, border=1, fill='#2a2a2a')
        self.images.append(img)
        
    def _ensure_min_images(self):
        while len(self.images) < 3:
            self._add_placeholder()

    def on_enter(self, event):
        self.target_states = self.hover_states

    def on_leave(self, event):
        self.target_states = self.default_states

    def lerp(self, start, end, factor):
        return start + (end - start) * factor

    def animate(self):
        needs_redraw = False
        factor = 0.1
        
        for i in range(3):
            # Safe check if images < 3 (shouldn't happen due to ensure_min)
            if i >= len(self.current_states): break
            
            current = self.current_states[i]
            target = self.target_states[i]
            
            if not all(math.isclose(c, t, abs_tol=0.01) for c, t in zip(current, target)):
                needs_redraw = True
                current[0] = self.lerp(current[0], target[0], factor)
                current[1] = self.lerp(current[1], target[1], factor)
                current[2] = self.lerp(current[2], target[2], factor)
                current[3] = self.lerp(current[3], target[3], factor)
        
        if needs_redraw:
            self.draw()
            
        self.after(16, self.animate)

    def draw(self):
        self.delete("all")
        center_x = self.winfo_width() / 2
        center_y = self.winfo_height() / 2
        
        self.create_rectangle(
            center_x - 70,
            center_y - 90,
            center_x + 70,
            center_y + 90,
            fill="#080808", 
            outline=""
        )
        
        # Ensure we have enough states if images changed size (should be 3 fixed)
        # self.images is dynamic list now, but we clamp to 3.
        
        for i, img in enumerate(self.images):
            if i >= len(self.current_states): break
            
            state = self.current_states[i]
            angle, off_x, off_y, scale = state
            
            if scale != 1.0:
                w, h = img.size
                new_size = (int(w * scale), int(h * scale))
                t_img = img.resize(new_size, Image.Resampling.LANCZOS)
            else:
                t_img = img.copy()
            
            t_img = t_img.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
            
            x = center_x + off_x
            y = center_y + off_y
            
            photo = ImageTk.PhotoImage(t_img)
            if not hasattr(self, 'photos'): self.photos = [None]*3
             # Resize list if needed
            while len(self.photos) <= i: self.photos.append(None)
            
            self.photos[i] = photo
            
            self.create_image(x, y, image=photo)


class GlassUploadZone(ctk.CTkCanvas):
    def __init__(self, master, width=350, height=280, icon=None, command=None, **kwargs):
        bg_color = kwargs.pop("bg", APP_BG)
        super().__init__(master, width=width, height=height, highlightthickness=0, bg=bg_color, **kwargs)
        
        self.width = width
        self.height = height
        self.command = command
        self.icon_image = icon
        self._img_refs = []  # Keep references to prevent GC

        self.border_color_default = "#333333" 
        self.border_color_hover = "#666666"   
        self.current_border_color = self.border_color_default
        
        self.icon_scale = 1.0
        self.target_icon_scale = 1.0
        
        self.image_path = None
        self.preview_photo = None
        self.close_btn_bbox = None 
        
        self.bg_image = self.create_gradient(width, height)
        self.bg_photo = ImageTk.PhotoImage(self.bg_image)

        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self._on_click)

        self.draw()
        self.animate()

    def create_gradient(self, w, h):
        return Image.new('RGB', (w, h), color="#121212")

    def animate(self):
        if not self.image_path: 
            if not math.isclose(self.icon_scale, self.target_icon_scale, abs_tol=0.01):
                self.icon_scale += (self.target_icon_scale - self.icon_scale) * 0.2
                self.draw() 
            
        self.after(16, self.animate)

    def on_enter(self, event):
        self.current_border_color = self.border_color_hover
        self.target_icon_scale = 1.1
        self.configure(cursor="hand2")
        self.draw()

    def on_leave(self, event):
        self.current_border_color = self.border_color_default
        self.target_icon_scale = 1.0
        self.configure(cursor="arrow")
        self.draw()

    def _on_click(self, event):
        if self.image_path and self.close_btn_bbox:
            x1, y1, x2, y2 = self.close_btn_bbox
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                self.clear_image()
                return

        if not self.image_path:
            from tkinter import filedialog
            file_path = filedialog.askopenfilename(
                title="Select Image",
                filetypes=[("Image Files", "*.jpg;*.jpeg;*.png")]
            )
            if file_path:
                self.load_image(file_path)
                if self.command:
                    self.command() 

    def load_image(self, path):
        self.image_path = path
        try:
            img = Image.open(path)
            size = 200
            img = ImageOps.fit(img, (size, size), Image.Resampling.LANCZOS)
            
            mask = Image.new('L', (size, size), 0)
            draw = ImageDraw.Draw(mask)
            draw.rounded_rectangle((0, 0, size, size), radius=16, fill=255)
            
            bg = Image.new('RGBA', (size, size), (0, 0, 0, 0))
            bg.paste(img, (0, 0), mask=mask)
            
            self.preview_photo = ImageTk.PhotoImage(bg)
            self.draw()
            
        except Exception as e:
            logger.error(f"Error loading image: {e}")
            self.image_path = None

    def clear_image(self):
        self.image_path = None
        self.preview_photo = None
        self.draw()
        if self.command:
            self.command()

    def draw(self):
        self.delete("all")
        
        r = 16 
        w, h = self.width, self.height
        dash = (5, 5) 
        color = self.current_border_color
        width = 2
        
        self.create_arc(2, 2, 2+2*r, 2+2*r, start=90, extent=90, style="arc", outline=color, width=width, dash=dash) 
        self.create_arc(w-2-2*r, 2, w-2, 2+2*r, start=0, extent=90, style="arc", outline=color, width=width, dash=dash) 
        self.create_arc(w-2-2*r, h-2-2*r, w-2, h-2, start=270, extent=90, style="arc", outline=color, width=width, dash=dash) 
        self.create_arc(2, h-2-2*r, 2+2*r, h-2, start=180, extent=90, style="arc", outline=color, width=width, dash=dash) 
        
        self.create_line(2+r, 2, w-2-r, 2, fill=color, width=width, dash=dash) 
        self.create_line(w-2, 2+r, w-2, h-2-r, fill=color, width=width, dash=dash) 
        self.create_line(w-2-r, h-2, 2+r, h-2, fill=color, width=width, dash=dash) 
        self.create_line(2, h-2-r, 2, 2+r, fill=color, width=width, dash=dash) 
        
        cx, cy = w/2, h/2
        
        if self.image_path and self.preview_photo:
            self.create_image(cx, cy, image=self.preview_photo, anchor="center")
            
            btn_size = 24
            pad = 12
            bx = w - pad - btn_size/2
            by = pad + btn_size/2
            
            self.close_btn_bbox = (bx - btn_size/2, by - btn_size/2, bx + btn_size/2, by + btn_size/2)
            
            self.create_oval(self.close_btn_bbox, fill="#000000", outline="#333333", width=1)
            
            x_padding = 7
            self.create_line(bx - btn_size/2 + x_padding, by - btn_size/2 + x_padding, 
                             bx + btn_size/2 - x_padding, by + btn_size/2 - x_padding, 
                             fill="white", width=2)
            self.create_line(bx + btn_size/2 - x_padding, by - btn_size/2 + x_padding, 
                             bx - btn_size/2 + x_padding, by + btn_size/2 - x_padding, 
                             fill="white", width=2)
            
        else:
            self.close_btn_bbox = None
            if self.icon_image:
                icon_sz = int(56 * self.icon_scale)
                scaled_img = self.icon_image.resize((icon_sz, icon_sz), Image.Resampling.LANCZOS)
                self.tk_icon = ImageTk.PhotoImage(scaled_img)
                self._img_refs.append(self.tk_icon)  # Prevent GC
                self.create_image(cx, cy - 40, image=self.tk_icon)
                
            self.create_text(cx, cy + 18, text="Drag and drop or click to upload", 
                             font=("Segoe UI", 12, "bold"), fill="white")
                             
            self.create_text(cx, cy + 50, text="Recommended size: 350 x 350. File\ntypes: JPG, PNG",
                             font=("Segoe UI", 10), fill="#888888", justify="center")


class InputCard(ctk.CTkFrame):
    def __init__(self, master, icon=None, title="", subtitle="", right_icon=None, command=None, on_remove=None, on_selected=None, **kwargs):
        if 'height' not in kwargs: kwargs['height'] = 66
        if 'width' not in kwargs: kwargs['width'] = 350
        if 'fg_color' not in kwargs: kwargs['fg_color'] = "#0f0f0f"
        if 'border_width' not in kwargs: kwargs['border_width'] = 1
        if 'border_color' not in kwargs: kwargs['border_color'] = "#333333"
        if 'corner_radius' not in kwargs: kwargs['corner_radius'] = 12
            
        super().__init__(master, **kwargs)
        
        self.command = command
        self.on_remove = on_remove
        self.on_selected = on_selected  # NEW: Callback after selection
        self.pack_propagate(False)
        self.configure(cursor="hand2")
        self.selected_path = None
        self.original_title = title
        self.original_subtitle = subtitle
        self.original_right_icon = right_icon

        self.right_icon_label = None

        def on_enter(e):
            self.configure(fg_color="#2a2a2a")
            if self.right_icon_label and not self.selected_path:
                self.right_icon_label.configure(text_color="white")
                
        def on_leave(e):
            self.configure(fg_color="#0f0f0f")
            if self.right_icon_label and not self.selected_path:
                self.right_icon_label.configure(text_color="#555555")

        self.bind("<Enter>", on_enter)
        self.bind("<Leave>", on_leave)
        self.bind("<Button-1>", self._on_click)

        self.grid_columnconfigure(1, weight=1)

        if icon:
            icon_bg = ctk.CTkFrame(self, width=40, height=40, fg_color="#262626", corner_radius=8)
            icon_bg.grid(row=0, column=0, padx=(16, 16), pady=13)
            icon_bg.pack_propagate(False)
            icon_bg.bind("<Button-1>", self._on_click)
            icon_label = ctk.CTkLabel(icon_bg, text="", image=icon)
            icon_label.pack(expand=True)
            icon_label.bind("<Button-1>", self._on_click)

        text_frame = ctk.CTkFrame(self, fg_color="transparent")
        text_frame.grid(row=0, column=1, sticky="w", pady=0)
        text_frame.bind("<Button-1>", self._on_click)

        self.title_label = ctk.CTkLabel(text_frame, text=title, font=("Segoe UI", 14, "bold"), text_color="white", height=18)
        self.title_label.pack(anchor="w", pady=0)
        self.title_label.bind("<Button-1>", self._on_click)

        self.subtitle_label = ctk.CTkLabel(text_frame, text=subtitle, font=("Segoe UI", 12), text_color="#666666", height=16)
        self.subtitle_label.pack(anchor="w")
        self.subtitle_label.bind("<Button-1>", self._on_click)

        if right_icon:
            self.right_icon_label = ctk.CTkLabel(self, text="", image=right_icon)
            self.right_icon_label.grid(row=0, column=2, padx=16)
            self.right_icon_label.bind("<Button-1>", self._on_click)
            
        self.close_btn = ctk.CTkLabel(self, text="✕", font=("Segoe UI", 14), text_color="white", cursor="hand2")
        self.close_btn.bind("<Button-1>", self._on_close_click)
            
    def set_selected(self, path):
        self.selected_path = path
        folder_name = os.path.basename(path) or path
        self.title_label.configure(text="Folder Selected")
        self.subtitle_label.configure(text=folder_name, text_color="white") 
        if self.right_icon_label: self.right_icon_label.grid_forget()
        self.close_btn.grid(row=0, column=2, padx=16)
        
        # CRITICAL FIX: Call on_selected callback AFTER path is assigned
        if self.on_selected:
            self.on_selected()

    def clear_selection(self):
        self.selected_path = None
        self.title_label.configure(text=self.original_title)
        self.subtitle_label.configure(text=self.original_subtitle, text_color="#666666")
        self.close_btn.grid_forget()
        if self.right_icon_label: self.right_icon_label.grid(row=0, column=2, padx=16)
        
        if self.on_remove:
            self.on_remove()

    def _on_close_click(self, event):
        self.clear_selection()
        return "break"

    def _on_click(self, event):
        if not self.selected_path:
            if self.command:
                path = self.command() 
                if path:
                    self.set_selected(path)


class TabBar(ctk.CTkCanvas):
    def __init__(self, master, icon_assets, command=None, **kwargs):
        self.width = 300
        self.height = 40
        self.corner_radius = 20
        super().__init__(master, width=self.width, height=self.height, bg=APP_BG, highlightthickness=0, **kwargs)
        
        self.icon_assets = icon_assets
        self.active_tab = "Home"
        self.tabs = ["Home", "Share"]
        self.command = command
        
        self.bind("<Button-1>", self._on_click)
        self.bind("<Configure>", self.draw)
        self.draw()

    def draw(self, event=None):
        self.delete("all")
        self.photo_refs = []
        w, h = self.winfo_width(), self.winfo_height()
        
        self._rounded_rect(0, 0, w, h, self.corner_radius, fill="#1E1E26", tags="bg")
        
        active_col = "white"
        tab_count = len(self.tabs)
        tab_w = w / tab_count
        pad = 4
        
        try:
            idx = self.tabs.index(self.active_tab)
        except ValueError:
            idx = 0
            
        x1 = (idx * tab_w) + pad
        x2 = ((idx + 1) * tab_w) - pad
        y1 = pad
        y2 = h - pad
        
        self._rounded_rect(x1, y1, x2, y2, (y2-y1)//2, fill=active_col, tags="indicator")
        
        for i, tab_name in enumerate(self.tabs):
            cx = (i * tab_w) + (tab_w / 2)
            cy = h / 2
            
            is_active = (tab_name == self.active_tab)
            color = "black" if is_active else "#A1A1AA"
            font_spec = ("Segoe UI", 10, "bold") if is_active else ("Segoe UI", 10)
            
            icon_key = tab_name.lower()
            ctk_icon = None
            if is_active:
                ctk_icon = self.icon_assets.get(f"{icon_key}_black") or self.icon_assets.get(icon_key)
            else:
                ctk_icon = self.icon_assets.get(icon_key)
            
            tk_icon = None
            if ctk_icon:
                try:
                    # Note: Using private API - may break in future versions
                    pil_img = ctk_icon._dark_image
                    target_size = ctk_icon._size
                    if target_size: pil_img = pil_img.resize(target_size, Image.Resampling.LANCZOS)
                    tk_icon = ImageTk.PhotoImage(pil_img)
                    self.photo_refs.append(tk_icon)
                except AttributeError:
                    # Private API changed - skip icon
                    pass

            if tk_icon:
                self.create_image(cx - 20, cy, image=tk_icon, anchor="center")
                self.create_text(cx + 15, cy, text=tab_name, fill=color, font=font_spec, anchor="center") 
            else:
                self.create_text(cx, cy, text=tab_name, fill=color, font=font_spec, anchor="center")

    def _rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        self.create_polygon(points, smooth=True, **kwargs)

    def _on_click(self, event):
        w = self.winfo_width()
        tab_w = w / len(self.tabs)
        idx = int(event.x // tab_w)
        if 0 <= idx < len(self.tabs):
            new_tab = self.tabs[idx]
            if new_tab != self.active_tab:
                self.active_tab = new_tab
                self.draw()
                # Use callback
                if self.command:
                    self.command(new_tab)


class GridGallery(ctk.CTkScrollableFrame):
    def __init__(self, master, width=300, height=300, **kwargs):
        # Default colors matching the theme
        if 'fg_color' not in kwargs: kwargs['fg_color'] = "transparent" # Or CARD_BG
        
        super().__init__(master, width=width, height=height, **kwargs)
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=1)
        
        self.image_count = 0
        self.images = [] # Keep refs

    def add_image(self, path):
        if not os.path.exists(path): return

        try:
            # Load and resize
            pil_img = Image.open(path)
            # Create a square thumbnail
            # Grid cell is roughly width/3 - padding. Say 90px?
            thumb_size = (90, 90)
            pil_img = ImageOps.fit(pil_img, thumb_size, Image.Resampling.LANCZOS)
            
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=thumb_size)
            self.images.append(ctk_img) # Keep ref
            
            # Create Card Frame
            row = self.image_count // 3
            col = self.image_count % 3
            
            card = ctk.CTkFrame(self, fg_color="#18181b", corner_radius=8)
            card.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")
            card.configure(cursor="hand2")
            
            # Click Handler
            def open_image(p=path):
                try:
                    os.startfile(p)
                except Exception as e:
                    logger.error(f"Failed to open image: {e}")

            # Bind to all parts of the card
            card.bind("<Button-1>", lambda e: open_image())
            
            # Image
            img_label = ctk.CTkLabel(card, text="", image=ctk_img, corner_radius=6)
            img_label.pack(padx=4, pady=(4, 2))
            img_label.bind("<Button-1>", lambda e: open_image())
            
            # Filename
            fname = os.path.basename(path)
            if len(fname) > 12: fname = fname[:9] + "..."
            
            lbl = ctk.CTkLabel(card, text=fname, font=("Segoe UI", 10), text_color="#a1a1aa")
            lbl.pack(pady=(0, 4))
            lbl.bind("<Button-1>", lambda e: open_image())
            
            self.image_count += 1
            
        except Exception as e:
            logger.debug(f"Error adding to grid: {e}")

    def reset(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.image_count = 0
        self.images = []
