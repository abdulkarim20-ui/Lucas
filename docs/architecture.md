# Lucas Architecture

## System Overview

Lucas is designed as a **multi-layered desktop application** with clear separation between UI, business logic, and system resources. The architecture emphasizes **privacy, performance, and user experience**.

## High-Level Architecture

```
┌───────────────────────────────────────────────────────────┐
│                      UI Layer                             │
│  ┌─────────────────┐         ┌──────────────────────┐    │
│  │   Home View     │         │    Share View        │    │
│  │  - Upload Face  │         │  - Select File/Folder│    │
│  │  - Select Folder│         │  - Display QR Code   │    │
│  │  - Scan Control │         │  - Copy Link         │    │
│  │  - Progress Bar │         │  - Share Control     │    │
│  └────────┬────────┘         └──────────┬───────────┘    │
└───────────┼────────────────────────────┼──────────────────┘
            │                            │
            │ Callbacks                  │ Callbacks
            ▼                            ▼
┌───────────────────────────────────────────────────────────┐
│                  Backend Services                         │
│  ┌──────────────────────┐    ┌─────────────────────────┐ │
│  │   FaceMatcher        │    │   ShareBackend          │ │
│  │  - Target Encoding   │    │  - ZIP Creation         │ │
│  │  - Image Processing  │    │  - Flask Server         │ │
│  │  - Match Detection   │    │  - QR Generation        │ │
│  │  - File Copying      │    │  - Link Generation      │ │
│  └──────────┬───────────┘    └──────────┬──────────────┘ │
└─────────────┼──────────────────────────┼──────────────────┘
              │                          │
              │ Threading                │ HTTP Server (Waitress)
              ▼                          ▼
┌───────────────────────────────────────────────────────────┐
│                 System Resources                          │
│                                                            │
│  📁 File System        🌐 Network Interface               │
│  - Read images         - Local IP detection               │
│  - Write matches       - HTTP serving                     │
│  - Create ZIP          - Same-network access              │
└───────────────────────────────────────────────────────────┘
```

## Component Details

### 1. UI Layer (CustomTkinter)

**Responsibility**: User interaction and visual feedback

**Components**:
- `HomeView`: Face scanning interface with drag-drop upload, folder selection, and real-time progress
- `ShareView`: File sharing interface with QR code display and link management
- `TabBar`: Navigation between Home and Share views
- Theme and styling constants

**Key Characteristics**:
- Non-blocking: All heavy operations run in background threads
- Reactive: Updates in real-time via callbacks
- Modern: Dark theme with glassmorphic design elements

---

### 2. Face Matching Service (`FaceMatcher`)

**Responsibility**: Offline face detection and matching

**Data Flow**:
```
Target Image → face_recognition → Encoding(s)
                                      ↓
Source Folder → List of Images → For each image:
                                      ↓
                    Load Image → face_recognition → Encoding(s)
                                      ↓
                    Compare distances with tolerance
                                      ↓
                    If match: Copy to output folder
                                      ↓
                    Update progress callback
```

**State Management**:
```python
class ScanState(Enum):
    IDLE       # No scan active
    RUNNING    # Scan in progress
    PAUSED     # Scan paused by user
    COMPLETED  # Scan finished successfully
    ERROR      # Scan failed (no face, library missing, etc.)
```

**Threading Model**:
- Main scan runs in daemon thread
- UI callbacks execute on main thread
- Pause/resume controlled via `threading.Event`

**Performance Optimizations**:
- Recursive folder traversal with early filtering
- Skip already-processed output folder
- Batch image processing without loading all into memory

---

### 3. File Sharing Service (`ShareBackend`)

**Responsibility**: Local HTTP server for file/folder sharing

**Data Flow**:
```
User selects path
    ↓
Is Directory?
    ├─→ Yes: Create ZIP → Store temp path
    └─→ No:  Use file path directly
         ↓
Start Waitress server (if not running)
         ↓
Generate QR code with local IP + port
         ↓
User scans QR → Browser opens → File download
```

**Server Architecture**:
- **Flask**: Lightweight routing for `/` (landing page) and `/download` (file serving)
- **Waitress**: Production WSGI server for stability
- **Threading**: Server runs in daemon thread to avoid blocking UI

**State Management**:
```python
state = {
    "zip_path": "",         # Temp ZIP path (if folder)
    "file_path": "",        # Direct file path (if single file)
    "is_single_file": bool, # File vs folder mode
    "port": 8000,           # Configured port
    "local_ip": "...",      # Auto-detected local IP
    "server_running": bool, # Server status
}
```

---

### 4. Configuration Management

**File**: `config.yaml`

**Purpose**: 
- Centralize all configurable parameters
- Enable easy deployment customization
- Avoid hardcoded constants

**Loaded by**: `backend/config.py` → singleton `config` instance

**Pattern**: Lazy-loaded with defaults fallback

---

### 5. Logging Infrastructure

**File**: `backend/logger.py`

**Log Levels**:
- `INFO`: Application flow, successful operations
- `WARNING`: Missing assets, fallback IP detection
- `ERROR`: Failed operations, missing libraries
- `DEBUG`: Detailed debugging info (disabled by default)

**Outputs**:
- `logs/lucas.log`: Persistent file log
- Console (stdout): Real-time monitoring

---

## Design Principles

### 1. Separation of Concerns
- **UI** knows nothing about face recognition algorithms
- **Backend** knows nothing about UI components
- Communication via **callbacks and events**

### 2. Thread Safety
- UI updates only on main thread
- Background threads signal via callbacks
- No shared mutable state between threads (except controlled via locks/events)

### 3. Graceful Degradation
- Missing `face_recognition` → Clear error message
- Missing YAML library → Use defaults
- No face in image → User feedback, no crash

### 4. Privacy by Design
- No network calls except local server
- No analytics, tracking, or telemetry
- All data processing happens locally

---

## Interaction Patterns

### Face Scanning Flow

```
User uploads reference image
    ↓
UI validates image
    ↓
User selects source folder
    ↓
UI enables "Start Scan" button
    ↓
User clicks "Start Scan"
    ↓
UI creates FaceMatcher instance
    ↓
UI calls run_face_matching_thread(callbacks)
    ↓
Background Thread:
    → Encode target face
    → Scan all images
    → For each match: Copy + callback
    → On completion: callback
    ↓
UI receives callbacks → Updates progress bar, match count
    ↓
Completion callback → Display results
```

### File Sharing Flow

```
User switches to Share tab
    ↓
User selects file/folder
    ↓
UI calls ShareBackend.start_sharing(path)
    ↓
Backend:
    → If folder: Create ZIP
    → Start server (if not running)
    → Generate QR code
    ↓
UI displays QR code + link
    ↓
Remote device scans QR → Opens browser → Downloads file
```

---

## Future Scalability

**Potential Enhancements**:
- Service layer abstraction for testability
- Plugin architecture for different file share backends
- Support for video face matching
- Multi-threaded image processing (parallel scans)
- Encrypted file sharing with password protection

**Architectural Impact**:
- Current design supports these additions without major refactoring
- Service boundaries are clear and extensible
- Configuration system can handle new parameters
