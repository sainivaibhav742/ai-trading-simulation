"""
Startup script for AI Trading System
"""
import subprocess
import sys
from pathlib import Path

def main():
    """Launch the Streamlit application"""
    print("=" * 60)
    print("🤖 AI Trading System - Starting...")
    print("=" * 60)
    
    # Get the UI directory
    ui_path = Path(__file__).parent / "trading_ai" / "ui" / "Home.py"
    
    if not ui_path.exists():
        print(f"❌ Error: Home.py not found at {ui_path}")
        sys.exit(1)
    
    print(f"\n📂 Launching from: {ui_path}")
    print("\n🌐 The app will open in your browser at: http://localhost:8501")
    print("\n💡 To stop the app, press Ctrl+C in this terminal")
    print("\n" + "=" * 60 + "\n")
    
    # Launch Streamlit
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run",
            str(ui_path),
            "--server.headless=true"
        ])
    except KeyboardInterrupt:
        print("\n\n👋 Shutting down AI Trading System...")
        print("=" * 60)

if __name__ == "__main__":
    main()
