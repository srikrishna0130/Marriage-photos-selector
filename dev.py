#!/usr/bin/env python3
"""
Wedding Photo Selector - Quick Development Server
Lightweight version for quick starts during development.
"""

import subprocess
import sys
import os
from pathlib import Path

def main():
    project_root = Path(__file__).parent
    
    print("\n🚀 Quick Start - Wedding Photo Selector\n")
    
    # Start backend
    print("Starting backend... (in new window)")
    backend_dir = project_root / 'backend'
    venv_activate = backend_dir / 'venv' / 'Scripts' / 'activate.bat'
    
    if sys.platform == 'win32':
        subprocess.Popen(
            f'start cmd /k "{venv_activate} && python app.py"',
            shell=True,
            cwd=str(backend_dir)
        )
    else:
        subprocess.Popen(
            ['gnome-terminal', '--', 'bash', '-c', 
             f'source venv/bin/activate && python app.py; exec bash'],
            cwd=str(backend_dir)
        )
    
    # Start frontend
    print("Starting frontend... (in new window)")
    frontend_dir = project_root / 'frontend'
    
    if sys.platform == 'win32':
        subprocess.Popen(
            'start cmd /k "npm run dev"',
            shell=True,
            cwd=str(frontend_dir)
        )
    else:
        subprocess.Popen(
            ['gnome-terminal', '--', 'bash', '-c', 
             'npm run dev; exec bash'],
            cwd=str(frontend_dir)
        )
    
    print("\n✅ Servers started in separate windows!")
    print("   Frontend: http://localhost:5173")
    print("   Backend:  http://localhost:5000")
    print("\n   Close the terminal windows to stop servers.\n")

if __name__ == '__main__':
    main()
