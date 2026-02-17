"""
Moltbot Installation Script
Verifies and installs Python dependencies for Moltbot
"""

import subprocess
import sys
import os

def install_dependencies():
    """Install Python dependencies"""
    print("Installing Python dependencies for Moltbot...")
    packages = [
        "fastapi",
        "uvicorn",
        "playwright",
        "langchain-groq",
        "beautifulsoup4"
    ]
    
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install"] + packages,
            check=True
        )
        print("✓ Python packages installed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install packages: {e}")
        return False

def install_playwright_browsers():
    """Install Playwright browsers"""
    print("Installing Playwright browsers...")
    try:
        subprocess.run(
            [sys.executable, "-m", "playwright", "install", "chromium"],
            check=True
        )
        print("✓ Playwright browsers installed")
        return True
    except subprocess.CalledProcessError:
        print("! Failed to install Playwright browsers (might already be installed)")
        return True # Proceed anyway as they might be there

def verify_server():
    """Verify server file exists"""
    if os.path.exists("backend/services/moltbot_server.py"):
        print("✓ Moltbot server file found")
        return True
    else:
        print("✗ Moltbot server file missing!")
        return False

def main():
    print("=== Moltbot Installation (Python) ===\n")
    
    if not install_dependencies():
        sys.exit(1)
        
    if not install_playwright_browsers():
        print("Warning: Browser installation had issues")
    
    if not verify_server():
        sys.exit(1)
    
    print("\n✓ Moltbot is ready! It will be started automatically by Jarvis.")

if __name__ == "__main__":
    # Ensure we are in the root or backend dir
    if os.path.exists("backend"):
        pass
    elif os.path.exists("services"):
        # We are in backend, move up one level for script consistency if needed
        # But script assumes running from root usually. 
        # Let's just run.
        pass
        
    main()
