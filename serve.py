"""
Job Finder — HTTP Server
------------------------
Serves the project folder on port 8765.

Usage:
    python serve.py

Then open: http://localhost:8765/job_report.html
"""

import http.server
import os
import socket
import sys

PORT = 8765
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def get_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        if not any(ext in args[0] for ext in ('.png', '.ico', '.css', '.js')):
            super().log_message(fmt, *args)


local_ip = get_local_ip()

print()
print("  Job Finder — HTTP Server")
print("  ========================")
print()
print(f"  מחשב זה:          http://localhost:{PORT}/job_report.html")
print(f"  מכשירים ברשת:     http://{local_ip}:{PORT}/job_report.html")
print()
print("  לעצירה: Ctrl+C")
print()

try:
    httpd = http.server.HTTPServer(("0.0.0.0", PORT), QuietHandler)
    httpd.serve_forever()
except KeyboardInterrupt:
    print("\nשרת עצר.")
    sys.exit(0)
except OSError as e:
    print(f"שגיאה: {e}")
    print(f"ייתכן שפורט {PORT} תפוס. נסה לסגור תהליכי Python אחרים.")
    sys.exit(1)
