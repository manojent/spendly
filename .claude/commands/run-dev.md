---
description: Start the Spendly dev server on port 5001 and report whether it booted
allowed-tools: Bash, Read
---

Start the Flask dev server for this project and confirm it came up cleanly.

1. Run `python app.py` in the background. It binds to port 5001, not 5000.
2. Wait for the startup output and check for a `Running on http://127.0.0.1:5001` line.
3. If the port is already in use, say so and report which process holds it rather than
   changing the port — 5001 is deliberate.
4. If the server fails to boot, show the traceback and name the file and line at fault.

Report the URL and leave the server running. Do not open a browser.
