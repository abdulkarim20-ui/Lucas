# Error Handling Strategy

## Overview

Lucas implements a **systematic approach to error handling** that prioritizes user experience, data integrity, and system stability. This document outlines how the application handles various edge cases and failure scenarios.

---

## 1. Face Detection Failures

### Scenario: No Face in Target Image

**Trigger**: User uploads an image that doesn't contain a detectable face

**Handling**:
```python
# In FaceMatcher.encode_target_face()
encodings = face_recognition.face_encodings(target_image)
if not encodings:
    logger.warning(f"No face found in target image: {path}")
    self.state = ScanState.ERROR
    return False
```

**User Experience**:
- Clear error message displayed in UI
- Scan button remains disabled
- User can upload a different image
- No crash or undefined behavior

**Logging**: `WARNING` level with image path

---

### Scenario: Multiple Faces in Target Image

**Handling**: 
- **Intentional design choice**: Accept all faces found
- Match against **any** of the faces in source images
- More flexible for group photos

**Logging**: `INFO` with face count

---

## 2. File System Edge Cases

### Scenario: Empty Source Folder

**Trigger**: User selects a folder with no images

**Handling**:
```python
if self.total_images == 0:
    logger.warning(f"No images found in {self.source_folder_path}")
    self.state = ScanState.COMPLETED
    if completion_callback:
        completion_callback(0, 0)
    return (0, 0)
```

**User Experience**:
- Scan completes immediately with "0 matches found"
- Clear feedback that no images were processed
- No hanging or infinite loading

**Logging**: `WARNING` with folder path

---

### Scenario: Corrupted or Invalid Image Files

**Trigger**: Image file can't be loaded by PIL or face_recognition

**Handling**:
```python
try:
    image = face_recognition.load_image_file(image_path)
    # ... processing
except Exception as e:
    logger.error(f"Error processing image {image_path}: {e}")
    # Continue to next image
```

**User Experience**:
- Corrupted images are skipped silently
- Processing continues for remaining images
- Error logged for debugging

**Logging**: `ERROR` level with image path and exception

---

### Scenario: Insufficient Disk Space

**Trigger**: Not enough space to create output folder or copy matches

**Handling**:
- OS will raise `OSError` during file operations
- Caught by top-level exception handler
- Logged as error

**User Experience**:
- Operation fails gracefully
- Error message displayed to user
- Partial results may be available

**Future Enhancement**: Pre-check available disk space before starting

---

### Scenario: Insufficient File Permissions

**Trigger**: Can't read source images or write to output folder

**Handling**:
```python
try:
    shutil.copy(source_path, dest_path)
except Exception as e:
    logger.error(f"Failed to copy {source_path}: {e}")
```

**User Experience**:
- Individual file failures logged
- Processing continues for accessible files
- User can check logs for details

**Logging**: `ERROR` with file paths and exception

---

## 3. Server and Network Issues

### Scenario: File Sharing Port Already in Use

**Trigger**: Another application is using port 8000

**Current Handling**:
- Server fails to start
- Exception raised in thread

**Improved Handling** (Future):
```python
try:
    serve(self.app, host='0.0.0.0', port=self.state['port'])
except OSError as e:
    if "address already in use" in str(e).lower():
        logger.error(f"Port {self.state['port']} already in use")
        # Try alternative port
        self.state['port'] += 1
        # Retry logic
```

**User Experience**:
- Clear error message: "Port 8000 is already in use"
- Suggestion to close other applications or change port in config
- Option to retry with different port

**Logging**: `ERROR` with port and exception

---

### Scenario: Network Interface Unavailable

**Trigger**: No active network interfaces (WiFi/Ethernet disabled)

**Handling**:
```python
def get_local_ip():
    try:
        # Connect to external DNS
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception as e:
        ip = "127.0.0.1"  # Fallback to localhost
        logger.warning(f"Failed to detect local IP, using fallback: {e}")
```

**User Experience**:
- Fallback to `127.0.0.1` (localhost)
- QR code still works for same-device testing
- Warning message to check network connection for remote access

**Logging**: `WARNING` with exception

---

## 4. Application State Management

### Scenario: User Pauses Then Closes Application

**Handling**:
- Daemon threads automatically terminate with main process
- No orphaned processes
- Temp ZIP files remain (cleanup on next run)

**Future Enhancement**: 
- Cleanup temp files in `__del__` method
- Persist scan state for resume after restart

---

### Scenario: Rapid Start/Stop/Pause Actions

**Handling**:
```python
# State machine prevents invalid transitions
def pause(self):
    if self.state == ScanState.RUNNING:
        self.state = ScanState.PAUSED
        # ...

def resume(self):
    if self.state == ScanState.PAUSED:
        self.state = ScanState.RUNNING
        # ...
```

**User Experience**:
- Only valid state transitions allowed
- Button states reflect current scan state
- No race conditions or undefined behavior

---

## 5. Dependency Failures

### Scenario: face_recognition Library Not Installed

**Trigger**: Import fails at startup

**Handling**:
```python
try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    logger.warning("face_recognition library not installed")

# Later:
if not FACE_RECOGNITION_AVAILABLE:
    logger.error("face_recognition library not available")
    self.state = ScanState.ERROR
    return False
```

**User Experience**:
- Clear error message: "Face recognition library not installed"
- Instructions to run: `pip install face-recognition`
- Application doesn't crash, file sharing still works

**Logging**: `WARNING` at startup, `ERROR` on attempted use

---

### Scenario: YAML Library Not Installed

**Trigger**: PyYAML not available during config loading

**Handling**:
```python
try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False

# Use defaults if YAML not available
if not YAML_AVAILABLE or not config_path.exists():
    self._config = self._defaults()
```

**User Experience**:
- Application runs with default configuration
- No user-visible impact
- Config file ignored

**Logging**: No specific logging (graceful degradation)

---

## Error Reporting Philosophy

### 1. **User-Facing Errors**
- Clear, actionable messages
- Avoid technical jargon
- Suggest next steps

### 2. **Developer Errors**
- Detailed logging with context
- Stack traces for debugging
- File paths and parameter values

### 3. **Silent Failures**
- Only for non-critical issues (e.g., single corrupted image)
- Always logged for debugging
- Don't interrupt user workflow

### 4. **Fail-Fast vs. Fail-Safe**
- **Fail-Fast**: Invalid target image (can't proceed without it)
- **Fail-Safe**: Corrupted source image (skip and continue)

---

## Future Improvements

1. **Pre-Flight Checks**
   - Validate disk space before processing
   - Check network availability before file sharing
   - Verify permissions on source folder

2. **User Notifications**
   - In-app notification system for non-blocking errors
   - Toast messages for warnings
   - Detailed error dialog with logs

3. **Retry Logic**
   - Automatic retry for transient network failures
   - Exponential backoff for port conflicts
   - Resume from last checkpoint on crash

4. **Telemetry** (Privacy-Preserving)
   - Anonymous error frequency tracking (opt-in)
   - Common failure patterns
   - No user data or file paths
