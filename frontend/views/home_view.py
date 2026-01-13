import customtkinter as ctk
import os
import threading
from PIL import Image
from frontend.theme import *
from frontend.components import GlassUploadZone, InputCard, GridGallery
from backend.processor import run_face_matching_thread

class HomeView(ctk.CTkFrame):
    def __init__(self, master, icons, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.icons = icons
        
        # CRITICAL FIX: Initialize state flags FIRST before creating UI
        self.matcher = None
        self.is_paused = False
        self.is_scanning = False
        
        # Grid Layout
        self.grid_columnconfigure(0, weight=0, minsize=350)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.create_left_column()
        self.create_right_column()

    def create_step_label(self, parent, step_text, title_text):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(anchor="w", pady=(0, GAP_XS), fill="x")
        
        ctk.CTkLabel(frame, text=step_text, font=FONT_H2, text_color="white").pack(side="left")
        ctk.CTkLabel(frame, text=f"  {title_text}", font=FONT_H2, text_color=TEXT_MUTED).pack(side="left")
        return frame

    def set_step_tick(self, frame, show):
        if not hasattr(frame, 'tick_label'):
            frame.tick_label = None
            
        if show:
            if frame.tick_label is None:
                frame.tick_label = ctk.CTkLabel(
                    frame,
                    text="✓",
                    font=("Segoe UI", 13, "bold"),
                    text_color="#22c55e"
                )
                frame.tick_label.pack(side="left", padx=(8, 0))
        else:
            if frame.tick_label:
                frame.tick_label.destroy()
                frame.tick_label = None

    def create_left_column(self):
        left_frame = ctk.CTkFrame(self, fg_color="transparent")
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(32, 12), pady=(10, 32))
        
        # Step 1: Upload Face
        self.step1_frame = self.create_step_label(left_frame, "Step 1:", "Upload Your Face")
        
        raw_camera_icon = None
        if self.icons.get("camera"):
            try:
                # Note: Using private API - may break in future versions
                raw_camera_icon = self.icons["camera"]._dark_image
            except AttributeError:
                pass  # Private API changed - will use None
            
        self.upload_area = GlassUploadZone(
            left_frame, 
            width=350, 
            height=280, 
            icon=raw_camera_icon,
            command=self.check_ready_state
        )
        self.upload_area.pack(pady=(0, GAP_SM))

        # Step 2: Select Target Folder
        self.step2_frame = self.create_step_label(left_frame, "Step 2:", "Select Target Folder")
        
        def select_folder():
            from tkinter import filedialog
            path = filedialog.askdirectory(title="Select Target Output Folder")
            if path:
                self.set_step_tick(self.step2_frame, True)
                # REMOVED: self.check_ready_state() - will be called after set_selected
                return path
            return None
        
        def on_folder_removed():
            self.set_step_tick(self.step2_frame, False)
            self.check_ready_state()

        self.folder_card = InputCard(
            left_frame,
            icon=self.icons.get("folder"),
            title="Target Output",
            subtitle="Select destination folder...",
            right_icon=self.icons.get("arrow_next"),
            command=select_folder,
            on_remove=on_folder_removed,
            on_selected=self.check_ready_state  # NEW: Call after path is set!
        )
        self.folder_card.pack(fill="x", pady=(0, GAP_SM))

        # Step 3: Let's Match
        self.step3_frame = self.create_step_label(left_frame, "Step 3:", "Let's Match")
        
        self.scan_btn = ctk.CTkButton(left_frame, 
                                      text="Start Scan",
                                      image=self.icons.get("scanner"),
                                      compound="left",
                                      font=FONT_H1, 
                                      fg_color=CARD_BG, 
                                      hover_color="#18181b", 
                                      border_width=1,
                                      border_color="#333333",
                                      height=45,
                                      corner_radius=50,
                                      width=220,
                                      state="disabled", 
                                      text_color=TEXT_MUTED,
                                      command=self.toggle_scan)
        self.scan_btn.pack(anchor="w", pady=(0, GAP_SM))

    def create_right_column(self):
        right_frame = ctk.CTkFrame(self, fg_color="transparent")
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(12, 32), pady=(10, 32))
        
        # Step 4: Final Match Results
        self.step4_frame = self.create_step_label(right_frame, "Step 4:", "Final Match Results")
        
        # Create Results Card
        self.results_card = ctk.CTkFrame(right_frame, fg_color=CARD_BG, border_width=1, border_color=BORDER_COLOR, corner_radius=15, height=380)
        
        self.results_card.pack(fill="x", expand=False, pady=(0, GAP_MD), padx=GAP_MD)
        self.results_card.pack_propagate(False) 
        
        # Gallery Placeholder Icon (Hidden when gallery active)
        self.gallery_placeholder = ctk.CTkFrame(self.results_card, fg_color="transparent")
        self.gallery_placeholder.place(relx=0.5, rely=0.5, anchor="center")
        
        if self.icons.get("gallery_placeholder"):
            ctk.CTkLabel(self.gallery_placeholder, text="", image=self.icons["gallery_placeholder"]).pack(pady=(0, 16))
            
        ctk.CTkLabel(self.gallery_placeholder, text="Gallery View", font=("Segoe UI", 18, "bold"), text_color="white").pack(pady=(0, 4))
        ctk.CTkLabel(self.gallery_placeholder, text="Matched photos will appear here.", 
                     font=("Segoe UI", 12), text_color=TEXT_MUTED).pack()
        
        # Actual Grid Gallery
        self.gallery = GridGallery(self.results_card, width=300, height=360, fg_color="transparent")
        
        # Create Progress Bar
        self.create_progress_bar(right_frame)

    def create_progress_bar(self, parent):
        self.progress_frame = ctk.CTkFrame(parent, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color=BORDER_COLOR)
        self.progress_frame.pack(fill="x", padx=GAP_MD, pady=(0, GAP_MD))
        
        # Header
        header = ctk.CTkFrame(self.progress_frame, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(12, 8))
        
        self.scan_status_label = ctk.CTkLabel(header, text="Scanning: 0/0", font=FONT_BODY, text_color="white")
        self.scan_status_label.pack(side="left")
        
        self.match_count_label = ctk.CTkLabel(header, text="Match Found: 0", font=FONT_BODY, text_color="white")
        self.match_count_label.pack(side="left", padx=(24, 0))
        
        self.percentage_label = ctk.CTkLabel(header, text="0%", font=FONT_BODY, text_color=ACCENT_COLOR) 
        self.percentage_label.pack(side="right")
        
        # Bar Container
        self.bar_bg = ctk.CTkFrame(self.progress_frame, height=6, fg_color="#222222", corner_radius=3)
        self.bar_bg.pack(fill="x", padx=16, pady=(0, 16))
        
        # Actual Bar
        self.progress_bar = ctk.CTkFrame(self.bar_bg, height=6, width=0, fg_color=ACCENT_COLOR, corner_radius=3)
        self.progress_bar.place(x=0, y=0)

    def check_ready_state(self):
        """Enable start button if all inputs are ready."""
        # Update Step 1 tick
        has_img = bool(self.upload_area.image_path)
        self.set_step_tick(self.step1_frame, has_img)
        
        has_folder = bool(self.folder_card.selected_path)
        
        # CRITICAL FIX: Use getattr with default value to handle initialization
        is_currently_scanning = getattr(self, 'is_scanning', False)
        
        # Enable if both are selected AND not currently scanning
        if has_img and has_folder and not is_currently_scanning:
            self.scan_btn.configure(
                state="normal", 
                fg_color=ACCENT_COLOR, 
                text_color="white", 
                hover_color="#4f52c6",
                text="Start Scan",
                image=self.icons.get("scanner")
            )
        else:
            self.scan_btn.configure(
                state="disabled", 
                fg_color=CARD_BG, 
                text_color=TEXT_MUTED, 
                hover_color=CARD_BG
            )

    def toggle_scan(self):
        if not self.is_scanning:
            self.start_scan()
        else:
            if self.is_paused:
                self.resume_scan()
            else:
                self.pause_scan()

    def start_scan(self):
        target_img = self.upload_area.image_path
        source_dir = self.folder_card.selected_path
        
        if not target_img or not source_dir:
            return
        
        if self.is_scanning:
            return

        # Reset completion ticks
        self.set_step_tick(self.step3_frame, False)
        self.set_step_tick(self.step4_frame, False)

        # SET FLAG IMMEDIATELY
        self.is_scanning = True
        
        # UI Update
        self.scan_btn.configure(text="Pause", image=self.icons.get("pause"))
        self.scan_status_label.configure(text="Scanning: 0/0", text_color="white")
        self.match_count_label.configure(text="Match Found: 0")
        self.percentage_label.configure(text="0%")
        self.gallery.reset()
        
        # Swap Placeholder with Gallery
        self.gallery_placeholder.place_forget()
        self.gallery.pack(fill="both", expand=True, padx=4, pady=4)
        
        self.is_paused = False
        
        # Start Thread
        self.matcher = run_face_matching_thread(
            target_image_path=target_img,
            source_folder_path=source_dir,
            progress_callback=self.update_progress,
            completion_callback=self.on_scan_complete,
            match_callback=self.on_match_found
        )

    def pause_scan(self):
        if self.matcher:
            self.matcher.pause()
            self.is_paused = True
            self.scan_btn.configure(text="Resume", image=self.icons.get("resume"))

    def resume_scan(self):
        if self.matcher:
            self.matcher.resume()
            self.is_paused = False
            self.scan_btn.configure(text="Pause", image=self.icons.get("pause"))

    def update_progress(self, filename, current, total, speed, match_count):
        self.after(0, lambda: self._update_progress_ui(current, total, match_count))

    def _update_progress_ui(self, current, total, match_count):
        pct = (current / total) if total > 0 else 0
        
        self.scan_status_label.configure(text=f"Scanning: {current}/{total}")
        self.match_count_label.configure(text=f"Match Found: {match_count}")
        self.percentage_label.configure(text=f"{int(pct * 100)}%")
        
        bg_width = self.bar_bg.winfo_width()
        bar_width = max(0, int(bg_width * pct))
        self.progress_bar.configure(width=bar_width)

    def on_match_found(self, image_path):
        self.after(0, lambda: self.gallery.add_image(image_path))

    def on_scan_complete(self, match_count, total):
        self.after(0, lambda: self._finish_scan(match_count))

    def _finish_scan(self, match_count):
        # RESET FLAG FIRST
        self.is_scanning = False
        
        # Reset matcher state
        self.matcher = None
        self.is_paused = False
        
        # Update UI
        self.scan_status_label.configure(text="Complete!", text_color="#22c55e")
        self.match_count_label.configure(text=f"Match Found: {match_count}")
        self.percentage_label.configure(text="100%")
        self.progress_bar.configure(width=self.bar_bg.winfo_width())
        
        # Mark steps complete
        self.set_step_tick(self.step3_frame, True)
        self.set_step_tick(self.step4_frame, True)
        
        # Re-enable button if inputs still valid
        self.check_ready_state()
