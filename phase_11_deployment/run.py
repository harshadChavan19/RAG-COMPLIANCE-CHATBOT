import subprocess
import sys
from pathlib import Path

def main():
    """Run the Streamlit application."""
    current_dir = Path(__file__).parent.resolve()
    app_path = current_dir / "app.py"
    
    if not app_path.exists():
        print(f"Error: Could not find Streamlit app at {app_path}", file=sys.stderr)
        sys.exit(1)
        
    print(f"Starting Streamlit app from {app_path}...", flush=True)
    
    # Run streamlit as a subprocess
    try:
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", str(app_path)],
            check=True
        )
    except subprocess.CalledProcessError as e:
        print(f"Streamlit process exited with error: {e}", file=sys.stderr)
        sys.exit(e.returncode)
    except KeyboardInterrupt:
        print("\nStreamlit app stopped by user.")
        sys.exit(0)

if __name__ == "__main__":
    main()
