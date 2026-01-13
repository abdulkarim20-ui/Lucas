# Lucas – Privacy-First Offline AI Utility

## Problem Statement

Managing large photo collections is challenging. Finding all photos of a specific person across thousands of images is time-consuming and manual. Additionally, sharing files/folders securely across devices without relying on cloud services or internet connectivity is often inconvenient.

## Solution

**Lucas** is a desktop application that solves these problems with:
- **Offline face recognition** that locates all images containing a specific person
- **Built-in local file sharing** that lets users instantly share photos or folders across devices on the same network — no third-party apps required

All processing happens locally on your device. No data ever leaves your machine.

## Who Is This For?

- 📸 Photographers managing large local photo libraries
- 🧑‍💻 Privacy-conscious users who avoid cloud AI services
- 🏠 Families organizing personal photo collections
- 🧪 Developers looking for a clean offline AI desktop reference

## Key Features

✨ **Privacy-First Design** - All face recognition runs offline, your photos never leave your device

🔍 **Multi-Face Matching** - Detects and matches multiple faces per image with configurable tolerance

⏸️ **Pause/Resume Scanning** - Long scans can be paused and resumed without losing progress

📱 **Built-in Local File Sharing (No External Apps)** - Share files/folders across devices without WhatsApp, Google Drive, or cloud services

🎯 **No Cloud Required** - Works completely offline, no internet connection needed

## Non-Goals

Lucas intentionally does NOT:
- Upload photos to cloud services
- Use external AI APIs or telemetry
- Require user accounts or authentication
- Replace large-scale photo platforms like Google Photos
- Depend on external file sharing applications or cloud storage providers

The goal is a **simple, private, local-first utility**.

## Built-in Local File Sharing (No External Apps)

Lucas includes a **custom-built local file sharing system** designed to remove the need for apps like WhatsApp, Google Drive, Nearby Share, or email attachments.

### How It Works
- User selects a file or folder inside Lucas
- Lucas automatically:
  - Creates a temporary ZIP (for folders)
  - Starts a lightweight local HTTP server
  - Generates a QR code pointing to the local download link
- Another device on the same network scans the QR code and downloads instantly

### Why This Matters
- 🚀 Faster than uploading to cloud services
- 🔒 No data leaves your local network
- 📦 No need to install any additional sharing app
- 📴 Works without internet access

## Tech Stack

- **Python** - Core application language
- **face_recognition (dlib)** - Offline face detection and matching
- **Flask + Waitress** - Custom-built local file sharing backend
- **CustomTkinter** - Modern, dark-themed desktop UI
- **QRCode** - QR code generation for easy sharing

## Architecture Overview

```
┌─────────────────────────────┐
│   UI Layer (CustomTkinter)  │
│  - Home View (Scanning)     │
│  - Share View (QR Sharing)  │
└──────────┬──────────────────┘
           │ callbacks
           ▼
┌─────────────────────────────┐
│  Backend Orchestrator       │
│  - FaceMatcher              │
│  - ShareBackend             │
└──────────┬──────────────────┘
           │
           ├─→ Face Scan Service (threaded)
           │   - Encodes target face
           │   - Processes images recursively
           │   - Saves matches to output folder
           │
           └─→ File Sharing Service (Flask server)
               - Creates ZIP for folders
               - Generates QR code
               - Serves files via HTTP
           ▼
┌─────────────────────────────┐
│   System Resources          │
│   - Local Disk              │
│   - Network Interface       │
└─────────────────────────────┘
```

The file sharing subsystem is a self-contained service that runs locally, serving files over the LAN using a controlled HTTP endpoint and QR-based discovery.

## Engineering Highlights

- Explicit state machine (`ScanState`) instead of boolean flags
- Thread-safe pause/resume using `threading.Event`
- Config-driven behavior with graceful fallback
- Early-exit face matching for performance and recall
- Clean separation of UI and business logic via callbacks
- Custom local file sharing backend using Flask + Waitress instead of relying on OS-specific or third-party sharing tools

## Installation

### Prerequisites
- Python 3.7 or higher
- CMake (for dlib installation)

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd lucas
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **For development (optional)**
   ```bash
   pip install -r requirements-dev.txt
   ```

4. **Run the application**
   ```bash
   python main.py
   ```

## Usage

### Face Matching

1. Click **"Click to Upload"** to select a reference image containing the person's face
2. Click **"Browse Folder"** to select the folder containing images to scan
3. Click **"Start Scan"** to begin processing
4. Matched images are saved to `<source_folder>/User Match/<reference_image_name>/`

### File Sharing

1. Switch to the **"Share"** tab
2. Select a file or folder to share
3. Scan the QR code with another device on the same network, or copy the link
4. Download the file/folder from the other device

## Configuration

Edit `config.yaml` to customize settings:

```yaml
scan:
  tolerance: 0.6          # Lower = stricter matching (0.0-1.0)
  output_folder: "User Match"

server:
  port: 8000              # File sharing server port

ui:
  theme: "dark"           # UI theme
  window_width: 960
  window_height: 600
```

## Design Decisions

### Why Waitress over Flask Dev Server?
Waitress is a production-ready WSGI server that provides stability and better performance for local file serving compared to Flask's development server.

### Why Threading for Face Scanning?
Face recognition is CPU-intensive. Running scans in a separate thread keeps the UI responsive and allows for pause/resume functionality without blocking the interface.

### Why Avoid Cloud APIs?
Privacy is a core principle. By running face recognition entirely offline with local models, users maintain complete control over their photos without data ever leaving their device.

### Why Keep Server Running?
Waitress doesn't support easy graceful shutdown in threaded mode. Keeping the server running and switching content is more efficient than repeatedly starting/stopping the server, especially since the port is only accessible on the local network.

## Project Structure

```
lucas/
├── backend/
│   ├── processor.py       # Face matching logic
│   ├── file_share.py      # Local file sharing server
│   ├── logger.py          # Centralized logging
│   └── config.py          # Configuration management
├── frontend/
│   ├── views/
│   │   ├── home_view.py   # Face scanning UI
│   │   └── share_view.py  # File sharing UI
│   ├── components.py      # Reusable UI components
│   └── theme.py           # UI theme constants
├── tests/
│   └── test_face_matcher.py  # Unit tests
├── docs/
│   ├── architecture.md    # Detailed architecture
│   └── error-handling.md  # Error handling strategy
├── logs/                  # Application logs (created at runtime)
├── config.yaml            # Application configuration
├── requirements.txt       # Production dependencies
├── requirements-dev.txt   # Development dependencies
└── main.py                # Application entry point
```

## Development

### Running Tests
```bash
pytest tests/ -v
```

### Logging
Logs are written to `logs/lucas.log` and console output. Adjust logging level in `backend/logger.py`.

## License

MIT License. See [LICENSE](LICENSE) file for details.

## Acknowledgments

Built with:
- [face_recognition](https://github.com/ageitgey/face_recognition) by Adam Geitgey
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) by Tom Schimansky

## Author

Created and maintained by **Abdulkarim**.

- GitHub: https://github.com/abdulkarim20-ui
