import os
import shutil
import subprocess
import platform

def build_server():
    # Define paths
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(backend_dir)
    src_tauri_dir = os.path.join(project_root, "frontend", "src-tauri")
    binaries_dir = os.path.join(src_tauri_dir, "binaries")
    
    # Ensure binaries directory exists
    os.makedirs(binaries_dir, exist_ok=True)
    
    # Target name depends on OS
    target_triple = "x86_64-pc-windows-msvc" # Assuming Windows x64 for this user
    exe_name = f"server-{target_triple}.exe"
    
    print("Building backend server with PyInstaller...")
    
    # Run PyInstaller via python module to ensure we use the venv version
    # --onefile: Create a single executable
    # --name: Name of the executable (internal)
    # --distpath: Where to put the output
    import sys
    subprocess.run([
        sys.executable, "-m", "PyInstaller",
        "-F",
        "index.py",
        "--name", "server",
        "--distpath", binaries_dir,
        "--clean"
    ], cwd=backend_dir, check=True)
    
    # Rename the output to match Tauri's sidecar expectation
    built_exe = os.path.join(binaries_dir, "server.exe")
    target_exe = os.path.join(binaries_dir, exe_name)
    
    if os.path.exists(built_exe):
        if os.path.exists(target_exe):
            os.remove(target_exe)
        os.rename(built_exe, target_exe)
        print(f"Server built and renamed to: {target_exe}")
    else:
        print("Error: Built executable not found.")

if __name__ == "__main__":
    import sys
    # Check if pyinstaller is installed
    subprocess.run([sys.executable, "-m", "PyInstaller", "--version"], check=True, stdout=subprocess.PIPE)
        
    build_server()
