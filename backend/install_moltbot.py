"""
Moltbot Installation Script
Verifies Node.js and installs Moltbot
"""

import subprocess
import sys

def check_node():
    """Check if Node.js is installed"""
    try:
        result = subprocess.run(["node", "--version"], capture_output=True, text=True)
        version = result.stdout.strip()
        print(f"✓ Node.js found: {version}")
        return True
    except FileNotFoundError:
        print("✗ Node.js not found")
        print("Please install Node.js from: https://nodejs.org/")
        return False

def check_npm():
    """Check if npm is installed"""
    try:
        # Use shell=True on Windows to properly resolve npm from PATH
        result = subprocess.run(
            ["npm", "--version"], 
            capture_output=True, 
            text=True,
            shell=True  # Required on Windows to find npm in system PATH
        )
        version = result.stdout.strip()
        print(f"✓ npm found: {version}")
        return True
    except FileNotFoundError:
        print("✗ npm not found")
        return False

def install_moltbot():
    """Install Moltbot globally"""
    print("\nInstalling Moltbot...")
    try:
        subprocess.run(
            ["npm", "install", "-g", "moltbot"],  # Correct package name
            check=True,
            shell=True  # Required on Windows
        )
        print("✓ Moltbot installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install Moltbot: {e}")
        return False

def verify_moltbot():
    """Verify Moltbot installation"""
    try:
        result = subprocess.run(
            ["npx", "moltbot", "--version"], 
            capture_output=True, 
            text=True, 
            timeout=10,
            shell=True  # Required on Windows
        )
        print(f"✓ Moltbot verified: {result.stdout.strip()}")
        return True
    except Exception as e:
        print(f"✗ Moltbot verification failed: {e}")
        return False

def main():
    print("=== Moltbot Installation ===\n")
    
    if not check_node():
        sys.exit(1)
    
    if not check_npm():
        sys.exit(1)
    
    if not install_moltbot():
        sys.exit(1)
    
    if not verify_moltbot():
        sys.exit(1)
    
    print("\n✓ All checks passed! Moltbot is ready to use.")
    print("You can now enable Moltbot in Jarvis Settings.")

if __name__ == "__main__":
    main()
