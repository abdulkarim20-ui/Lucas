"""
FaceMatcher - Face Recognition Module for Lucas
Compares a target face with images in a source folder and saves matches
"""

import os
import shutil
import time
import threading
from typing import Callable, Optional, Tuple, List
from enum import Enum

# Import logging and config
from backend.logger import logger
from backend.config import config

# Try to import face_recognition
try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    logger.warning("face_recognition library not installed. Run: pip install face-recognition")


class ScanState(Enum):
    """Enumeration of possible scan states"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"


class FaceMatcher:
    """
    Face matching class that compares a target face with images in a source folder.
    Matched images are copied to an output folder.
    """
    
    # Supported image extensions
    IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif'}
    
    def __init__(self, target_image_path: str, source_folder_path: str, output_folder_name: str = None, tolerance: float = None):
        """
        Initialize the FaceMatcher.
        
        Args:
            target_image_path: Path to the target face image
            source_folder_path: Path to folder containing images to scan
            output_folder_name: Name of folder to save matched images (defaults to config)
            tolerance: Face comparison tolerance (defaults to config, lower = stricter)
        """
        self.target_image_path = target_image_path
        self.source_folder_path = source_folder_path
        self.output_folder_name = output_folder_name or config.get('scan', 'output_folder')
        self.output_folder_path = os.path.join(source_folder_path, self.output_folder_name)
        # Use 0.6 as default (library default) for stronger matching, override with tolerance param if provided
        self.tolerance = tolerance if tolerance is not None else 0.6
        
        self.target_encodings = []
        self.state = ScanState.IDLE
        self._stop_requested = False
        self._pause_event = threading.Event()
        self._pause_event.set()  # Not paused initially
        
        self.total_images = 0
        self.processed_count = 0
        self.match_count = 0
        self.current_file = ""
        
        logger.info(f"FaceMatcher initialized with tolerance={self.tolerance}")
        
    def get_image_files(self) -> List[str]:
        """Get list of image files in source folder (recursive)."""
        image_files = []
        for root, dirs, files in os.walk(self.source_folder_path):
            # Skip the output folder (safe check)
            if os.path.abspath(root).startswith(os.path.abspath(self.output_folder_path)):
                continue
            for file in files:
                if os.path.splitext(file)[1].lower() in self.IMAGE_EXTENSIONS:
                    image_files.append(os.path.join(root, file))
        return image_files
    
    def encode_target_face(self) -> bool:
        """
        Load and encode the target face.
        
        Returns:
            True if encoding successful, False otherwise
        """
        if not FACE_RECOGNITION_AVAILABLE:
            logger.error("face_recognition library not available")
            self.state = ScanState.ERROR
            return False
            
        try:
            logger.info(f"Encoding target face: {self.target_image_path}")
            target_image = face_recognition.load_image_file(self.target_image_path)
            encodings = face_recognition.face_encodings(target_image)
            
            if not encodings:
                logger.warning(f"No face found in target image: {self.target_image_path}")
                self.state = ScanState.ERROR
                return False
            
            self.target_encodings = encodings  # Use all faces found
            logger.info(f"Found {len(encodings)} face(s) in target image")
            return True
            
        except Exception as e:
            logger.error(f"Error encoding target face: {e}")
            self.state = ScanState.ERROR
            return False
    
    def compare_image(self, image_path: str, tolerance: Optional[float] = None) -> bool:
        """
        Compare an image with the target face.
        
        Args:
            image_path: Path to image to compare
            tolerance: Face comparison tolerance (lower = stricter). Uses self.tolerance if None.
            
        Returns:
            True if match found, False otherwise
        """
        if tolerance is None:
            tolerance = self.tolerance
            
        if not self.target_encodings:
            return False
            
        try:
            image = face_recognition.load_image_file(image_path)
            face_encodings = face_recognition.face_encodings(image)
            
            for dest_encoding in face_encodings:
                for source_encoding in self.target_encodings:
                    distance = face_recognition.face_distance(
                        [source_encoding], dest_encoding
                    )[0]
                    if distance < tolerance:
                        return True
                    
            return False
            
        except Exception as e:
            logger.debug(f"Error comparing image {image_path}: {e}")
            return False
    
    def process_images(
        self, 
        progress_callback: Optional[Callable[[str, int, int, float, int], None]] = None,
        completion_callback: Optional[Callable[[int, int], None]] = None,
        match_callback: Optional[Callable[[str], None]] = None
    ) -> Tuple[int, int]:
        """
        Process all images in source folder and find matches.
        
        Args:
            progress_callback: Called with (filename, current_idx, total, speed_fps, match_count)
            completion_callback: Called with (match_count, total_processed)
            match_callback: Called with (matched_image_path) when a match is found
            
        Returns:
            Tuple of (match_count, total_processed)
        """
        if not FACE_RECOGNITION_AVAILABLE:
            logger.error("face_recognition library not available")
            self.state = ScanState.ERROR
            if completion_callback:
                completion_callback(0, 0)
            return (0, 0)
        
        self.state = ScanState.RUNNING
        self._stop_requested = False
        logger.info("Starting face matching process")
        
        # Encode target face
        if not self.encode_target_face():
            self.state = ScanState.ERROR
            if completion_callback:
                completion_callback(0, 0)
            return (0, 0)
        
        # Create output folder
        os.makedirs(self.output_folder_path, exist_ok=True)
        
        # Get image files
        image_files = self.get_image_files()
        self.total_images = len(image_files)
        self.processed_count = 0
        self.match_count = 0
        
        if self.total_images == 0:
            logger.warning(f"No images found in {self.source_folder_path}")
            self.state = ScanState.COMPLETED
            if completion_callback:
                completion_callback(0, 0)
            return (0, 0)
        
        logger.info(f"Found {self.total_images} images to process")
        
        start_time = time.time()
        
        # Create specific output folder for this target image
        target_name = os.path.splitext(os.path.basename(self.target_image_path))[0]
        target_output_folder = os.path.join(self.output_folder_path, target_name)
        os.makedirs(target_output_folder, exist_ok=True)
        
        for idx, image_path in enumerate(image_files):
            # Check for stop request
            if self._stop_requested:
                break
                
            # Check for pause
            self._pause_event.wait()
            
            self.current_file = os.path.basename(image_path)
            self.processed_count = idx + 1
            
            # Calculate speed
            elapsed = time.time() - start_time
            speed = self.processed_count / elapsed if elapsed > 0 else 0
            
            # Call progress callback
            if progress_callback:
                progress_callback(self.current_file, self.processed_count, self.total_images, speed, self.match_count)
            
            # Exhaustive multi-face matching strategy
            try:
                dest_image_path = image_path
                dest_image = face_recognition.load_image_file(dest_image_path)
                dest_face_encodings = face_recognition.face_encodings(dest_image)

                # Use compare_faces for stronger matching (library-optimized decision boundary)
                matched = False
                
                for source_encoding in self.target_encodings:
                    for dest_encoding in dest_face_encodings:
                        # Use compare_faces with tolerance (same as old strong matcher)
                        if face_recognition.compare_faces(
                            [source_encoding],
                            dest_encoding,
                            tolerance=self.tolerance
                        )[0]:
                            matched = True
                            break
                    if matched:
                        break
                
                # Only copy once per image if any face matched
                if matched:
                    self.match_count += 1
                    
                    # Copy matched image to output folder
                    dest_filename = os.path.basename(image_path)
                    dest_copy_path = os.path.join(target_output_folder, dest_filename)
                    
                    # Handle duplicates
                    if os.path.exists(dest_copy_path):
                        name, ext = os.path.splitext(dest_filename)
                        counter = 1
                        while os.path.exists(dest_copy_path):
                            dest_copy_path = os.path.join(target_output_folder, f"{name}_{counter}{ext}")
                            counter += 1
                    
                    shutil.copy(dest_image_path, dest_copy_path)
                    
                    # NOTIFY MATCH
                    if match_callback:
                        match_callback(image_path)

            except Exception as e:
                logger.error(f"Error processing image {image_path}: {e}")
        
        # Set final state
        if self._stop_requested:
            self.state = ScanState.IDLE
            logger.info("Scan stopped by user")
        else:
            self.state = ScanState.COMPLETED
            logger.info(f"Scan completed: {self.match_count} matches found out of {self.processed_count} images processed")
        
        if completion_callback:
            completion_callback(self.match_count, self.processed_count)
            
        return (self.match_count, self.processed_count)
    
    def pause(self):
        """Pause processing."""
        if self.state == ScanState.RUNNING:
            self.state = ScanState.PAUSED
            self._pause_event.clear()
            logger.info("Scan paused")
    
    def resume(self):
        """Resume processing."""
        if self.state == ScanState.PAUSED:
            self.state = ScanState.RUNNING
            self._pause_event.set()
            logger.info("Scan resumed")
    
    def stop(self):
        """Stop processing."""
        self._stop_requested = True
        self._pause_event.set()  # Unpause to allow clean exit
        logger.info("Stop requested")
    
    @property
    def is_running(self) -> bool:
        """Check if scan is currently running"""
        return self.state == ScanState.RUNNING
    
    @property
    def is_paused(self) -> bool:
        """Check if scan is currently paused"""
        return self.state == ScanState.PAUSED


def run_face_matching_thread(
    target_image_path: str,
    source_folder_path: str,
    progress_callback: Optional[Callable[[str, int, int, float, int], None]] = None,
    completion_callback: Optional[Callable[[int, int], None]] = None,
    match_callback: Optional[Callable[[str], None]] = None
) -> FaceMatcher:
    """
    Start face matching in a background thread.
    
    Args:
        target_image_path: Path to target face image
        source_folder_path: Path to source folder
        progress_callback: Progress update callback
        completion_callback: Completion callback
        match_callback: Match found callback
        
    Returns:
        FaceMatcher instance (can be used to pause/resume/stop)
    """
    matcher = FaceMatcher(target_image_path, source_folder_path)
    
    def run():
        matcher.process_images(progress_callback, completion_callback, match_callback)
    
    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    
    return matcher
