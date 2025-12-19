#!/usr/bin/env python3
"""
F1 Race Replay - Web Interface

This is the main entry point for the NiceGUI-based web interface.
Run this file to start the web server.

Usage:
    python main_web.py
    python main_web.py --port 8080
    python main_web.py --reload  # For development

Then open http://localhost:8080 in your browser.
"""

import argparse
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    parser = argparse.ArgumentParser(
        description='F1 Race Replay - Web Interface',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main_web.py                    # Start on default port 8080
    python main_web.py --port 3000        # Use custom port
    python main_web.py --reload           # Enable auto-reload for development
    python main_web.py --host 0.0.0.0     # Listen on all interfaces
        """
    )

    parser.add_argument(
        '--host',
        type=str,
        default='127.0.0.1',
        help='Host to bind to (default: 127.0.0.1)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=8080,
        help='Port to listen on (default: 8080)'
    )
    parser.add_argument(
        '--reload',
        action='store_true',
        help='Enable auto-reload for development'
    )
    parser.add_argument(
        '--no-browser',
        action='store_true',
        help='Do not open browser automatically'
    )

    args = parser.parse_args()

    print(f"""
╔═══════════════════════════════════════════════════════════╗
║                   F1 RACE REPLAY                          ║
║                   Web Interface                           ║
╠═══════════════════════════════════════════════════════════╣
║  Server starting at: http://{args.host}:{args.port:<5}                  ║
║  Press Ctrl+C to stop                                     ║
╚═══════════════════════════════════════════════════════════╝
    """)

    # Import and run the app
    try:
        from src.web.app import run_app
        run_app(
            host=args.host,
            port=args.port,
            reload=args.reload,
        )
    except ImportError as e:
        print(f"Error: Missing dependencies. Please install required packages:")
        print(f"  pip install nicegui plotly")
        print(f"\nDetails: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nShutting down...")
        sys.exit(0)


if __name__ == '__main__':
    main()
