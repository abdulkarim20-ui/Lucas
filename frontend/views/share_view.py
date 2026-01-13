import customtkinter as ctk
from PIL import Image, ImageTk
import os
from datetime import datetime
from frontend.theme import *
from backend.file_share import ShareBackend
from backend.logger import logger

def get_folder_stats(folder_path):
    """Get folder statistics: item count, total size, and last modified time"""
    item_count = 0
    total_size = 0
    
    try:
        for root, dirs, files in os.walk(folder_path):
            item_count += len(files) + len(dirs)
            for file in files:
                try:
                    file_path = os.path.join(root, file)
                    total_size += os.path.getsize(file_path)
                except:
                    pass
        
        # Get last modified time
        mod_time = os.path.getmtime(folder_path)
        mod_datetime = datetime.fromtimestamp(mod_time)
        
        # Format date
        today = datetime.now().date()
        mod_date = mod_datetime.date()
        
        if mod_date == today:
            date_str = "Today"
        else:
            date_str = mod_datetime.strftime("%b %d, %Y")
        
        time_str = mod_datetime.strftime("%I:%M %p").lstrip("0")
        
        # Format size
        size_gb = total_size / (1024 ** 3)
        if size_gb >= 1:
            size_str = f"{size_gb:.1f} GB"
        else:
            size_mb = total_size / (1024 ** 2)
            size_str = f"{size_mb:.1f} MB"
        
        return item_count, size_str, f"{date_str} • {time_str}"
    except Exception as e:
        logger.debug(f"Error getting folder stats: {e}")
        return 0, "0 B", "Unknown"

class ShareView(ctk.CTkFrame):
    def __init__(self, master, icons, on_back_to_home=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.icons = icons
        self.on_back_to_home = on_back_to_home
        
        # Initialize ShareBackend
        self.share_backend = ShareBackend()
        self.current_folder_path = None
        self.current_qr_image = None
        self.current_link = ""
        
        # Main container with padding
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=48, pady=48)
        
        # Configure main container grid
        main_container.grid_columnconfigure(0, weight=1)
        main_container.grid_columnconfigure(1, weight=0, minsize=24)  # Gap
        main_container.grid_columnconfigure(2, weight=1)
        main_container.grid_rowconfigure(0, weight=1)  # Top section expands
        main_container.grid_rowconfigure(1, weight=0)  # Bottom section fixed
        
        # Top section: Two equal boxes side-by-side (50/50)
        top_section = ctk.CTkFrame(main_container, fg_color="transparent")
        top_section.grid(row=0, column=0, columnspan=3, sticky="nsew", pady=(0, 24))
        
        # Configure equal columns for top section
        top_section.grid_columnconfigure(0, weight=1, minsize=350)
        top_section.grid_columnconfigure(1, weight=0, minsize=20)
        top_section.grid_columnconfigure(2, weight=1, minsize=350)
        top_section.grid_rowconfigure(0, weight=0)  # Label row
        top_section.grid_rowconfigure(1, weight=1)  # Box row
        
        # Step 1 Label (outside box) with checkmark support
        step1_label_frame = ctk.CTkFrame(top_section, fg_color="transparent")
        step1_label_frame.grid(row=0, column=0, sticky="w", pady=(0, 12))
        
        self.step1_checkmark = None  # Will be added when folder is selected
        
        # Two-tone label style to match HomeView
        ctk.CTkLabel(
            step1_label_frame,
            text="Step 1:",
            font=FONT_H2,
            text_color="white"
        ).pack(side="left")
        
        self.step1_label = ctk.CTkLabel(
            step1_label_frame,
            text="  Select File or Folder",
            font=FONT_H2,
            text_color=TEXT_MUTED
        )
        self.step1_label.pack(side="left")
        
        # Step 2 Label (outside box)
        step2_label_frame = ctk.CTkFrame(top_section, fg_color="transparent")
        step2_label_frame.grid(row=0, column=2, sticky="w", pady=(0, 12))
        
        ctk.CTkLabel(
            step2_label_frame,
            text="Step 2:",
            font=FONT_H2,
            text_color="white"
        ).pack(side="left")
        
        ctk.CTkLabel(
            step2_label_frame,
            text="  Scan QR or Copy Link",
            font=FONT_H2,
            text_color=TEXT_MUTED
        ).pack(side="left")
        
        # Left Box - File/Folder Selection (no internal label)
        # Left Box - File/Folder Selection (no internal label)
        self.left_box = FolderSelectionBox(
            top_section,
            folder_icon=self.icons.get("folder"),
            height=420,
            on_folder_selected=self.on_folder_selected,
            on_folder_removed=self.on_folder_removed
        )
        self.left_box.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        
        # Right section container for QR box and URL section
        right_container = ctk.CTkFrame(top_section, fg_color="transparent")
        right_container.grid(row=1, column=2, sticky="nsew", padx=(12, 0))
        right_container.grid_rowconfigure(0, weight=1)  # QR box expands
        right_container.grid_rowconfigure(1, weight=0)  # URL section fixed
        right_container.grid_columnconfigure(0, weight=1)
        
        # Right Box - QR Code Display (QR code only, no URL inside)
        self.right_box = QRCodeBox(
            right_container,
            qr_icon=self.icons.get("scanQR_large"),
            height=350
        )
        self.right_box.grid(row=0, column=0, sticky="nsew")
        
        # URL and Copy button section (below QR box)
        self.url_section = URLSection(
            right_container,
            link_icon=self.icons.get("link"),
            on_copy_link=self.on_copy_link
        )
        self.url_section.grid(row=1, column=0, sticky="ew", pady=(16, 0))
        
        # Bottom section: Back Button (centered)
        bottom_section = ctk.CTkFrame(main_container, fg_color="transparent")
        bottom_section.grid(row=1, column=0, columnspan=3, sticky="", pady=(24, 0))
        
        # Back to Home button
        self.back_btn = ctk.CTkButton(
            bottom_section,
            text="← Back to Home",
            font=("Segoe UI", 13),
            fg_color="transparent",
            hover_color="#1a1a1a",
            border_width=1,
            border_color="#333333",
            text_color="#666666",
            corner_radius=8,
            height=40,
            width=200,
            cursor="hand2",
            command=self.on_back_to_home if self.on_back_to_home else None
        )
        self.back_btn.pack()
    
    def on_folder_selected(self, folder_path):
        """Called when a folder is selected"""
        try:
            # Add checkmark to Step 1 label
            if not self.step1_checkmark:
                checkmark_label = ctk.CTkLabel(
                    self.step1_label.master,
                    text="✓",
                    font=("Segoe UI", 13, "bold"),
                    text_color="#22c55e",  # Green color
                    anchor="w"
                )
                checkmark_label.pack(side="left", padx=(0, 6))
                self.step1_checkmark = checkmark_label
            
            # Start sharing and get link and QR
            link, qr_pil_image = self.share_backend.start_sharing(folder_path)
            
            # Store current state
            self.current_folder_path = folder_path
            self.current_qr_image = qr_pil_image
            self.current_link = link
            
            # Update QR Code display
            self.right_box.set_qr_image(qr_pil_image)
            
            # Update URL section with link
            self.url_section.set_link(link)
            
        except Exception as e:
            logger.error(f"Error starting share: {e}")
    
    def on_folder_removed(self):
        """Called when folder is removed"""
        try:
            # Remove checkmark from Step 1 label
            if self.step1_checkmark:
                self.step1_checkmark.destroy()
                self.step1_checkmark = None
            
            # Stop sharing
            self.share_backend.stop_sharing()
            
            # Clear state
            self.current_folder_path = None
            self.current_qr_image = None
            self.current_link = ""
            
            # Reset QR Code display
            self.right_box.clear_qr()
            
            # Reset URL section
            self.url_section.clear_link()
            
        except Exception as e:
            logger.error(f"Error stopping share: {e}")
    
    def on_copy_link(self):
        """Handle copy link action"""
        if self.current_link:
            self.clipboard_clear()
            self.clipboard_append(self.current_link)


class FolderSelectionBox(ctk.CTkCanvas):
    """File/Folder selection box with dashed border and centered content"""
    
    def __init__(self, master, folder_icon=None, height=400, 
                 on_folder_selected=None, on_folder_removed=None, **kwargs):
        bg_color = kwargs.pop("bg", APP_BG)
        super().__init__(master, highlightthickness=0, bg=bg_color, **kwargs)
        
        self.folder_icon = folder_icon
        self.height = height
        self.corner_radius = 16
        self.on_folder_selected = on_folder_selected
        self.on_folder_removed = on_folder_removed
        
        # State
        self.selected_folder_path = None
        self.is_loaded = False
        self.continue_btn = None
        
        # Load folder icon in larger size
        self.folder_icon_large = None
        if folder_icon:
            try:
                # Note: Using private API - may break in future versions
                pil_img = folder_icon._dark_image
                pil_img_large = pil_img.resize((56, 56), Image.Resampling.LANCZOS)
                self.folder_icon_large = ctk.CTkImage(
                    light_image=pil_img_large,
                    dark_image=pil_img_large,
                    size=(56, 56)
                )
            except AttributeError:
                # Private API changed - skip icon
                pass
            except Exception as e:
                logger.debug(f"Error loading folder icon: {e}")
        
        self.border_color_default = "#333333"
        self.border_color_hover = "#555555"
        self.current_border_color = self.border_color_default
        
        self.bind("<Configure>", self.on_configure)
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        
        self.draw()
    
    def on_configure(self, event):
        self.draw()
    
    def on_enter(self, event):
        self.current_border_color = self.border_color_hover
        self.draw()
    
    def on_leave(self, event):
        self.current_border_color = self.border_color_default
        self.draw()
    
    def select_folder(self):
        """Handle folder selection"""
        from tkinter import filedialog
        folder_path = filedialog.askdirectory(title="Select Folder to Share")
        if folder_path:
            self.selected_folder_path = folder_path
            self.is_loaded = True
            self.draw()
            
            # Callback
            if self.on_folder_selected:
                self.on_folder_selected(folder_path)
    
    def remove_folder(self):
        """Handle folder removal"""
        self.selected_folder_path = None
        self.is_loaded = False
        self.continue_btn = None
        self.draw()
        
        # Callback
        if self.on_folder_removed:
            self.on_folder_removed()
    
    def on_continue(self):
        """Handle continue button click - folder is already selected, this is just UI feedback"""
        # The folder is already selected and sharing is active
        # This button can be used for future functionality if needed
        pass
    
    def draw(self):
        self.delete("all")
        
        w = self.winfo_width()
        h = self.winfo_height()
        
        if w <= 1 or h <= 1:
            return
        
        # Professional UI: Different borders for empty vs loaded state
        r = 20  # Softer corner radius for premium feel
        color = self.current_border_color
        width = 2
        
        # LOADED STATE: Solid border (professional restraint)
        if self.is_loaded:
            # Solid subtle border - no dashes
            self.create_arc(4, 4, 4+2*r, 4+2*r, start=90, extent=90, style="arc", outline=color, width=width)
            self.create_arc(w-4-2*r, 4, w-4, 4+2*r, start=0, extent=90, style="arc", outline=color, width=width)
            self.create_arc(w-4-2*r, h-4-2*r, w-4, h-4, start=270, extent=90, style="arc", outline=color, width=width)
            self.create_arc(4, h-4-2*r, 4+2*r, h-4, start=180, extent=90, style="arc", outline=color, width=width)
            
            self.create_line(4+r, 4, w-4-r, 4, fill=color, width=width)
            self.create_line(w-4, 4+r, w-4, h-4-r, fill=color, width=width)
            self.create_line(w-4-r, h-4, 4+r, h-4, fill=color, width=width)
            self.create_line(4, h-4-r, 4, 4+r, fill=color, width=width)
        
        # EMPTY STATE: Dashed border (indicates interactive drop zone)
        else:
            dash = (8, 6)
            self.create_arc(4, 4, 4+2*r, 4+2*r, start=90, extent=90, style="arc", outline=color, width=width, dash=dash)
            self.create_arc(w-4-2*r, 4, w-4, 4+2*r, start=0, extent=90, style="arc", outline=color, width=width, dash=dash)
            self.create_arc(w-4-2*r, h-4-2*r, w-4, h-4, start=270, extent=90, style="arc", outline=color, width=width, dash=dash)
            self.create_arc(4, h-4-2*r, 4+2*r, h-4, start=180, extent=90, style="arc", outline=color, width=width, dash=dash)
            
            self.create_line(4+r, 4, w-4-r, 4, fill=color, width=width, dash=dash)
            self.create_line(w-4, 4+r, w-4, h-4-r, fill=color, width=width, dash=dash)
            self.create_line(w-4-r, h-4, 4+r, h-4, fill=color, width=width, dash=dash)
            self.create_line(4, h-4-r, 4, 4+r, fill=color, width=width, dash=dash)
        
        # Clear previous widgets
        for widget in self.winfo_children():
            widget.destroy()
        
        if self.is_loaded and self.selected_folder_path:
            # LOADED STATE - Match reference design
            
            # Main Card Container
            card_frame = ctk.CTkFrame(
                self, 
                fg_color="#141414",  # Darker card background
                corner_radius=16,
                border_width=1,
                border_color="#2b2b2b"
            )
            card_frame.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.9, relheight=0.85)
            
            # Grid layout for card
            card_frame.grid_columnconfigure(0, weight=1)
            card_frame.grid_rowconfigure(0, weight=0) # Folder Info
            card_frame.grid_rowconfigure(1, weight=1) # Spacer/Status
            card_frame.grid_rowconfigure(2, weight=0) # Buttons
            
            # --- Top Section: Folder Info ---
            info_frame = ctk.CTkFrame(card_frame, fg_color="transparent")
            info_frame.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 0))
            
            # Folder Stats
            item_count, size_str, mod_time_str = get_folder_stats(self.selected_folder_path)
            
            # Icon (Left)
            if self.folder_icon_large:
                icon_label = ctk.CTkLabel(
                    info_frame,
                    text="",
                    image=self.folder_icon_large
                )
                icon_label.pack(side="left", anchor="n")
                
            # Text Details (Right of icon)
            text_frame = ctk.CTkFrame(info_frame, fg_color="transparent")
            text_frame.pack(side="left", fill="both", expand=True, padx=(16, 0))
            
            # Folder Name
            folder_name = os.path.basename(self.selected_folder_path) or self.selected_folder_path
            if len(folder_name) > 25:
                folder_name = folder_name[:22] + "..."
                
            ctk.CTkLabel(
                text_frame,
                text=folder_name,
                font=("Segoe UI", 18, "bold"),
                text_color="white",
                anchor="w"
            ).pack(fill="x")
            
            # Subtitle: "Folder • 128 items • 1.2 GB"
            stats_text = f"Folder • {item_count} items • {size_str}"
            ctk.CTkLabel(
                text_frame,
                text=stats_text,
                font=("Segoe UI", 13),
                text_color="#888888",
                anchor="w"
            ).pack(fill="x", pady=(2, 0))
            
            # --- Middle Section: Status ---
            status_frame = ctk.CTkFrame(card_frame, fg_color="transparent")
            status_frame.grid(row=1, column=0, sticky="w", padx=24, pady=20)
            
            # Ready to Share Row
            ready_row = ctk.CTkFrame(status_frame, fg_color="transparent")
            ready_row.pack(anchor="w")
            
            # Green dot
            dot_canvas = ctk.CTkCanvas(ready_row, width=8, height=8, highlightthickness=0, bg="#141414")
            dot_canvas.pack(side="left", padx=(0, 8))
            dot_canvas.create_oval(1, 1, 7, 7, fill="#22c55e", outline="")
            
            ctk.CTkLabel(
                ready_row,
                text="Ready to Share",
                font=("Segoe UI", 14, "bold"),
                text_color="white"
            ).pack(side="left")
            
            # Last modified
            ctk.CTkLabel(
                status_frame,
                text=f"Last modified: {mod_time_str}",
                font=("Segoe UI", 13),
                text_color="#666666"
            ).pack(anchor="w", pady=(4, 0))
            
            # --- Bottom Section: Buttons ---
            buttons_frame = ctk.CTkFrame(card_frame, fg_color="transparent")
            buttons_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 20))
            
            # Change Source (> Button styled)
            # Using a frame to simulate the look if needed, or just a button
            change_btn = ctk.CTkButton(
                buttons_frame,
                text="Change Source >",
                font=("Segoe UI", 13),
                fg_color="#1f1f1f",
                hover_color="#2a2a2a",
                text_color="#a0a0a0",
                corner_radius=8,
                height=42,
                anchor="w",
                command=self.select_folder
            )
            change_btn.pack(side="left", fill="x", expand=True, padx=(0, 12)) 
            # Note: The reference image shows "Change Source >" fully left aligned in its box? 
            # Actually it looks like a button taking up 50% width roughly.
            
            # Continue Button
            continue_btn = ctk.CTkButton(
                buttons_frame,
                text="↗ Continue",
                font=("Segoe UI", 13, "bold"),
                fg_color=ACCENT_COLOR,
                hover_color="#4f52c6",
                text_color="white",
                corner_radius=8,
                height=42,
                command=self.on_continue
            )
            continue_btn.pack(side="left", fill="x", expand=True)
            
            self.continue_btn = continue_btn
            
        else:
            # EMPTY STATE
            content_frame = ctk.CTkFrame(self, fg_color="transparent")
            content_frame.place(relx=0.5, rely=0.5, anchor="center")
            
            # Folder icon
            if self.folder_icon_large:
                icon_label = ctk.CTkLabel(
                    content_frame,
                    text="",
                    image=self.folder_icon_large
                )
                icon_label.pack(pady=(0, 24))
            
            # Main title
            ctk.CTkLabel(
                content_frame,
                text="Select File or Folder",
                font=("Segoe UI", 18, "bold"),
                text_color="white"
            ).pack(pady=(0, 8))
            
            # Subtitle
            ctk.CTkLabel(
                content_frame,
                text="to Share via Local Network",
                font=("Segoe UI", 12),
                text_color=TEXT_MUTED
            ).pack(pady=(0, 16))
            
            # Browse button
            browse_btn = ctk.CTkButton(
                content_frame,
                text="Browse Source",
                font=("Segoe UI", 13, "bold"),
                fg_color="transparent",
                border_width=1,
                border_color="white",
                text_color="white",
                hover_color="#1a1a1a",
                corner_radius=25,
                height=40,
                width=180,
                cursor="hand2",
                command=self.select_folder
            )
            browse_btn.pack()


class QRCodeBox(ctk.CTkCanvas):
    """QR Code display box with dashed border - QR code only"""
    
    def __init__(self, master, qr_icon=None, height=200, **kwargs):
        bg_color = kwargs.pop("bg", APP_BG)
        super().__init__(master, highlightthickness=0, bg=bg_color, **kwargs)
        
        self.qr_icon = qr_icon
        self.current_qr_ctk_image = None
        self.height = height
        self.corner_radius = 16
        self.is_loaded = False
        
        self.border_color_default = "#333333"
        self.border_color_hover = "#555555"
        self.current_border_color = self.border_color_default
        
        self.bind("<Configure>", self.on_configure)
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        
        # Content frame for QR code (centered)
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        
        # Default QR placeholder
        self.qr_label = None
        if qr_icon:
            self.qr_label = ctk.CTkLabel(
                self.content_frame,
                text="",
                image=qr_icon
            )
            self.qr_label.pack()
        
        # Place content frame initially
        self.content_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        self.draw()
    
    def on_configure(self, event):
        self.draw()
        # Update content frame position
        w = self.winfo_width()
        h = self.winfo_height()
        if w > 1 and h > 1:
            self.content_frame.place(relx=0.5, rely=0.5, anchor="center")
    
    def on_enter(self, event):
        self.current_border_color = self.border_color_hover
        self.draw()
    
    def on_leave(self, event):
        self.current_border_color = self.border_color_default
        self.draw()
    
    def draw(self):
        self.delete("all")
        
        w = self.winfo_width()
        h = self.winfo_height()
        
        if w <= 1 or h <= 1:
            return
        
        # Professional UI: Different borders for empty vs loaded state
        r = 20  # Softer corner radius for premium feel
        color = self.current_border_color
        width = 2
        
        # LOADED STATE: Solid border
        if self.is_loaded:
            # Solid subtle border - no dashes
            self.create_arc(4, 4, 4+2*r, 4+2*r, start=90, extent=90, style="arc", outline=color, width=width)
            self.create_arc(w-4-2*r, 4, w-4, 4+2*r, start=0, extent=90, style="arc", outline=color, width=width)
            self.create_arc(w-4-2*r, h-4-2*r, w-4, h-4, start=270, extent=90, style="arc", outline=color, width=width)
            self.create_arc(4, h-4-2*r, 4+2*r, h-4, start=180, extent=90, style="arc", outline=color, width=width)
            
            self.create_line(4+r, 4, w-4-r, 4, fill=color, width=width)
            self.create_line(w-4, 4+r, w-4, h-4-r, fill=color, width=width)
            self.create_line(w-4-r, h-4, 4+r, h-4, fill=color, width=width)
            self.create_line(4, h-4-r, 4, 4+r, fill=color, width=width)
        
        # EMPTY STATE: Dashed border (indicates interactive drop zone)
        else:
            dash = (8, 6)
            self.create_arc(4, 4, 4+2*r, 4+2*r, start=90, extent=90, style="arc", outline=color, width=width, dash=dash)
            self.create_arc(w-4-2*r, 4, w-4, 4+2*r, start=0, extent=90, style="arc", outline=color, width=width, dash=dash)
            self.create_arc(w-4-2*r, h-4-2*r, w-4, h-4, start=270, extent=90, style="arc", outline=color, width=width, dash=dash)
            self.create_arc(4, h-4-2*r, 4+2*r, h-4, start=180, extent=90, style="arc", outline=color, width=width, dash=dash)
            
            self.create_line(4+r, 4, w-4-r, 4, fill=color, width=width, dash=dash)
            self.create_line(w-4, 4+r, w-4, h-4-r, fill=color, width=width, dash=dash)
            self.create_line(w-4-r, h-4, 4+r, h-4, fill=color, width=width, dash=dash)
            self.create_line(4, h-4-r, 4, 4+r, fill=color, width=width, dash=dash)
    
    def set_qr_image(self, qr_pil_image):
        """Set the actual QR code from PIL image"""
        try:
            self.is_loaded = True
            
            # Clear QR label
            if self.qr_label:
                self.qr_label.destroy()
                self.qr_label = None
            
            # Convert PIL QR to CTkImage (200x200)
            qr_resized = qr_pil_image.resize((200, 200), Image.Resampling.LANCZOS)
            self.current_qr_ctk_image = ctk.CTkImage(
                light_image=qr_resized,
                dark_image=qr_resized,
                size=(200, 200)
            )
            
            # Create QR label
            self.qr_label = ctk.CTkLabel(
                self.content_frame,
                text="",
                image=self.current_qr_ctk_image
            )
            self.qr_label.pack()
            
            self.draw()
            
        except Exception as e:
            logger.error(f"Error setting QR image: {e}")
    
    def clear_qr(self):
        """Clear QR and show placeholder"""
        self.is_loaded = False
        
        # Clear QR label
        if self.qr_label:
            self.qr_label.destroy()
            self.qr_label = None
        
        if self.qr_icon:
            self.qr_label = ctk.CTkLabel(
                self.content_frame,
                text="",
                image=self.qr_icon
            )
            self.qr_label.pack()
        
        self.draw()


class URLSection(ctk.CTkFrame):
    """URL and Copy button section - appears below QR box"""
    
    def __init__(self, master, link_icon=None, on_copy_link=None, **kwargs):
        super().__init__(
            master,
            fg_color="transparent",
            **kwargs
        )
        
        self.link_icon = link_icon
        self.on_copy_link = on_copy_link
        self.current_link = ""
        
        # URL input field style container
        url_container = ctk.CTkFrame(self, fg_color="#1a1a1a", corner_radius=8, border_width=1, border_color="#333333")
        url_container.pack(side="left", fill="x", expand=True, padx=(0, 12))
        
        # URL label (acts as input field display)
        self.url_label = ctk.CTkLabel(
            url_container,
            text="Waiting for share...",
            font=("Segoe UI", 12),
            text_color="#888888",
            anchor="w"
        )
        self.url_label.pack(fill="x", padx=12, pady=10)
        
        # Copy button
        self.copy_btn = ctk.CTkButton(
            self,
            text="Copy",
            font=("Segoe UI", 11, "bold"),
            fg_color="#1a1a1a",
            hover_color="#2a2a2a",
            border_width=1,
            border_color="#333333",
            text_color="white",
            corner_radius=8,
            height=40,
            width=100,
            cursor="hand2",
            image=link_icon if link_icon else None,
            compound="left",
            command=self.copy_link
        )
        self.copy_btn.pack(side="left")
        self.copy_btn.configure(state="disabled")
    
    def set_link(self, link):
        """Set the shareable link"""
        self.current_link = link
        if link:
            self.url_label.configure(text=link, text_color="white")
            self.copy_btn.configure(state="normal")
        else:
            self.url_label.configure(text="Waiting for share...", text_color="#888888")
            self.copy_btn.configure(state="disabled")
    
    def clear_link(self):
        """Clear the link"""
        self.current_link = ""
        self.url_label.configure(text="Waiting for share...", text_color="#888888")
        self.copy_btn.configure(state="disabled")
        self.copy_btn.configure(text="Copy", fg_color="#1a1a1a", border_color="#333333")
    
    def copy_link(self):
        """Copy link to clipboard"""
        if self.current_link and self.on_copy_link:
            self.on_copy_link()
            # Feedback
            self.copy_btn.configure(text="Copied!", fg_color="#2a2a2a", border_color="#444444")
            # Reset after 2 seconds
            self.after(2000, lambda: self.copy_btn.configure(text="Copy", fg_color="#1a1a1a", border_color="#333333"))