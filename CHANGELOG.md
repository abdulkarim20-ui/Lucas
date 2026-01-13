# Changelog

All notable changes to the Lucas project will be documented in this file.

## [1.0.0] - 2026-01-13

### Added
- **Offline face recognition** with privacy-first design - no data leaves your device
- **Multi-face matching** with configurable tolerance (default: 0.6)
- **Pause/Resume scanning** for long-running face detection jobs
- **Local file sharing** via QR code without requiring internet or cloud services
- **Config-driven architecture** with `config.yaml` for easy deployment customization
- **Centralized logging** with file and console output (`logs/lucas.log`)
- **Comprehensive documentation**:
  - Professional README with problem/solution framework
  - Architecture documentation with component diagrams
  - Error handling strategy documentation
- **Unit test suite** demonstrating edge case handling
- **State machine pattern** using `ScanState` enum for clean state management
- **Cross-platform run scripts** (`run.sh` for Linux/Mac, `run.bat` for Windows)

### Technical Highlights
- Threading model keeps UI responsive during CPU-intensive face recognition
- Early-exit matching strategy for optimal performance
- Library-optimized decision boundary using `compare_faces()` for strong recall
- Graceful error handling for missing dependencies, corrupted images, and edge cases
- Clean separation of concerns between UI and business logic

### Dependencies
- Python 3.7+
- face_recognition (dlib)
- CustomTkinter
- Flask + Waitress
- QRCode
- PyYAML
