import os
import zipfile
import threading
import qrcode
import socket
import uuid
from flask import Flask, send_file, render_template_string
from waitress import serve

from backend.logger import logger
from backend.config import config

def get_local_ip():
    """Get local IP address reliably using socket connection."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Connect to external DNS (doesn't actually send data)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        logger.debug(f"Local IP detected: {ip}")
    except Exception as e:
        ip = "127.0.0.1"  # Fallback
        logger.warning(f"Failed to detect local IP, using fallback: {e}")
    finally:
        s.close()
    return ip

class ShareBackend:
    def __init__(self):
        self.app = Flask(__name__)
        self.state = {
            "zip_path": "",
            "file_path": "", # For single file sharing
            "is_single_file": False,
            "port": config.get('server', 'port'),
            "local_ip": get_local_ip(),
            "session_id": str(uuid.uuid4())[:8],
            "server_running": False,
            "server_thread": None,
            "current_filename": ""
        }
        self._setup_routes()
        logger.info(f"ShareBackend initialized with port {self.state['port']}")

    def _setup_routes(self):
        @self.app.route('/')
        def home():
            filename = self.state["current_filename"]
            html_content = f'''
            <!DOCTYPE html>
            <html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Lucas Share</title><style>
                body {{ font-family: 'Segoe UI', sans-serif; background: #0b0e14; color: white; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; }}
                .container {{ border: 1px solid #333; padding: 40px; border-radius: 20px; background: #121212; text-align: center; max-width: 90%; width: 400px; }}
                .btn {{ background: #007AFF; border: none; color: white; padding: 15px 30px; text-decoration: none; border-radius: 12px; display: inline-block; margin-top: 30px; font-weight: 600; font-size: 16px; transition: background 0.2s; }}
                .btn:hover {{ background: #0066CC; }}
                h2 {{ margin-bottom: 10px; font-weight: 600; }}
                p {{ color: #888; margin-top: 0; }}
                .icon {{ font-size: 64px; margin-bottom: 20px; }}
            </style></head><body>
            <div class="container">
                <div class="icon">{"📄" if self.state["is_single_file"] else "📦"}</div>
                <h2>Ready to Download</h2>
                <p>{filename}</p>
                <a href="/download" class="btn">Download Now</a>
            </div></body></html>
            '''
            return render_template_string(html_content)

        @self.app.route('/download')
        def download_file():
            path_to_send = self.state["zip_path"] if not self.state["is_single_file"] else self.state["file_path"]
            
            if os.path.exists(path_to_send):
                attachment_filename = os.path.basename(path_to_send)
                return send_file(path_to_send, as_attachment=True, download_name=attachment_filename)
            return "File not found.", 404

    def start_sharing(self, path):
        """
        Start sharing a file or folder. 
        Returns (url, qr_image_pil)
        """
        self.state["current_filename"] = os.path.basename(path)
        logger.info(f"Starting share for: {self.state['current_filename']}")
        
        if os.path.isdir(path):
            self.state["is_single_file"] = False
            # Create Zip with unique filename
            zip_filename = f"{os.path.basename(path)}.zip"
            self.state["zip_path"] = os.path.join(os.getcwd(), f"temp_share_{uuid.uuid4().hex}.zip")
            
            logger.info(f"Creating ZIP archive: {self.state['zip_path']}")
            with zipfile.ZipFile(self.state["zip_path"], 'w', zipfile.ZIP_DEFLATED) as zipf:
                for r, d, files in os.walk(path):
                    for f in files:
                        zipf.write(os.path.join(r, f), os.path.relpath(os.path.join(r, f), path))
            logger.info(f"ZIP archive created successfully")
        else:
            self.state["is_single_file"] = True
            self.state["file_path"] = path
            logger.info(f"Sharing single file: {path}")

        # Start Server if not running
        if not self.state["server_running"]:
            self.state["server_running"] = True
            logger.info(f"Starting file share server on port {self.state['port']}")
            self.state["server_thread"] = threading.Thread(
                target=lambda: serve(self.app, host='0.0.0.0', port=self.state["port"]), 
                daemon=True
            )
            self.state["server_thread"].start()

        # Generate Link and QR
        link = f"http://{self.state['local_ip']}:{self.state['port']}/"
        logger.info(f"Share link generated: {link}")
        qr = qrcode.make(link)
        
        return link, qr

    def stop_sharing(self):
        """
        Stop sharing (Clean up temp files).
        Note: Waitress server doesn't support easy shutdown in thread, 
        so we just clean up the file access conceptually by clearing state logic if needed,
        but for this implementation we keep the server running and just change state content.
        Real shutdown would require a different WSGI server or process management.
        For this app, keeping the port open is acceptable as long as we can switch content.
        """
        logger.info("Stopping share session")
        # Clean up the dynamically named zip file
        if self.state["zip_path"] and os.path.exists(self.state["zip_path"]):
            try:
                os.remove(self.state["zip_path"])
                logger.info(f"Removed temporary ZIP: {self.state['zip_path']}")
            except Exception as e:
                logger.error(f"Failed to remove ZIP file: {e}")
        self.state["zip_path"] = ""
        self.state["file_path"] = ""
