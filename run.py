"""Entry point for C2 Demo."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from server.app import create_app

if __name__ == "__main__":
    app = create_app()
    host = "0.0.0.0"
    port = 8080

    print("=" * 60)
    print("  C2 Demo")
    print("=" * 60)
    print(f"\n  Dashboard: http://127.0.0.1:{port}/")
    print(f"  Agents:    http://127.0.0.1:{port}/agents")
    print(f"  Commands:  http://127.0.0.1:{port}/commands")
    print(f"  Create Agent: http://127.0.0.1:{port}/create-agent")
    print("\n" + "=" * 60)
    print("  Press Ctrl+C to stop the server")
    print("=" * 60 + "\n")

    app.run(host=host, port=port, debug=False, threaded=True)
