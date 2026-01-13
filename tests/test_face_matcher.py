"""
Unit tests for FaceMatcher
Demonstrates testing capability and edge case handling
"""

import pytest
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import tempfile
from backend.processor import FaceMatcher, ScanState
from PIL import Image


class TestFaceMatcher:
    """Test suite for face matching functionality"""
    
    def test_no_face_in_target_image(self):
        """Test that FaceMatcher handles images with no faces gracefully"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a simple non-face image (solid color)
            img = Image.new('RGB', (100, 100), color='blue')
            target_path = Path(tmpdir) / "no_face.jpg"
            img.save(target_path)
            
            # Create matcher
            matcher = FaceMatcher(str(target_path), tmpdir)
            
            # Should return False when encoding a non-face image
            result = matcher.encode_target_face()
            assert result is False
            assert matcher.state == ScanState.ERROR
    
    def test_empty_source_folder(self):
        """Test that FaceMatcher handles empty folders gracefully"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a simple target image (won't be used since folder is empty)
            target = Path(tmpdir) / "target.jpg"
            Image.new('RGB', (100, 100)).save(target)
            
            # Create empty source folder
            source_folder = Path(tmpdir) / "empty"
            source_folder.mkdir()
            
            matcher = FaceMatcher(str(target), str(source_folder))
            
            # Process should complete with 0 matches
            matches, processed = matcher.process_images()
            
            assert matches == 0
            assert processed == 0
            assert matcher.state == ScanState.COMPLETED
    
    def test_initialization_uses_config(self):
        """Test that FaceMatcher uses configuration values"""
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "target.jpg"
            Image.new('RGB', (100, 100)).save(target)
            
            # Create matcher without specifying tolerance
            matcher = FaceMatcher(str(target), tmpdir)
            
            # Should use config value (0.5 from config.yaml)
            assert matcher.tolerance == 0.5
            assert matcher.output_folder_name == "User Match"
    
    def test_custom_tolerance(self):
        """Test that custom tolerance overrides config"""
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "target.jpg"
            Image.new('RGB', (100, 100)).save(target)
            
            # Create matcher with custom tolerance
            matcher = FaceMatcher(str(target), tmpdir, tolerance=0.3)
            
            assert matcher.tolerance == 0.3
    
    def test_state_transitions(self):
        """Test that state management works correctly"""
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "target.jpg"
            Image.new('RGB', (100, 100)).save(target)
            
            matcher = FaceMatcher(str(target), tmpdir)
            
            # Initial state
            assert matcher.state == ScanState.IDLE
            assert not matcher.is_running
            assert not matcher.is_paused
            
            # Simulate state changes
            matcher.state = ScanState.RUNNING
            assert matcher.is_running
            assert not matcher.is_paused
            
            matcher.pause()
            assert matcher.state == ScanState.PAUSED
            assert not matcher.is_running
            assert matcher.is_paused
            
            matcher.resume()
            assert matcher.state == ScanState.RUNNING
            assert matcher.is_running
            assert not matcher.is_paused


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
