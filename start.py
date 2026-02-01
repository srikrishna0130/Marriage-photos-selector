#!/usr/bin/env python3
"""
Wedding Photo Selector - Server Startup Script

Starts both backend and frontend servers with proper process management.
"""

import subprocess
import sys
import time
import signal
import os
from pathlib import Path
import threading
import webbrowser

# ANSI color codes for terminal output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

class ServerManager:
    """Manages backend and frontend server processes."""
    
    def __init__(self):
        self.backend_process = None
        self.frontend_process = None
        self.project_root = Path(__file__).parent
        self.backend_dir = self.project_root / 'backend'
        self.frontend_dir = self.project_root / 'frontend'
        self.shutdown_flag = threading.Event()
        
    def print_banner(self):
        """Print startup banner."""
        print(f"\n{Colors.BOLD}{Colors.OKCYAN}")
        print("=" * 60)
        print("   Wedding Photo Selector - Server Manager")
        print("=" * 60)
        print(f"{Colors.ENDC}\n")
    
    def check_dependencies(self):
        """Check if required dependencies are installed."""
        print(f"{Colors.OKBLUE}🔍 Checking dependencies...{Colors.ENDC}")
        
        # Check backend
        venv_python = self.backend_dir / 'venv' / 'Scripts' / 'python.exe'
        if not venv_python.exists():
            print(f"{Colors.FAIL}❌ Backend virtual environment not found!{Colors.ENDC}")
            print(f"{Colors.WARNING}   Run: cd backend && python -m venv venv && venv\\Scripts\\activate && pip install -r requirements.txt{Colors.ENDC}")
            return False
        
        # Check frontend
        node_modules = self.frontend_dir / 'node_modules'
        if not node_modules.exists():
            print(f"{Colors.FAIL}❌ Frontend dependencies not installed!{Colors.ENDC}")
            print(f"{Colors.WARNING}   Run: cd frontend && npm install{Colors.ENDC}")
            return False
        
        print(f"{Colors.OKGREEN}✅ All dependencies installed{Colors.ENDC}\n")
        return True
    
    def start_backend(self):
        """Start Flask backend server."""
        print(f"{Colors.OKBLUE}🚀 Starting backend server...{Colors.ENDC}")
        
        venv_python = self.backend_dir / 'venv' / 'Scripts' / 'python.exe'
        app_file = self.backend_dir / 'app.py'
        
        try:
            self.backend_process = subprocess.Popen(
                [str(venv_python), str(app_file)],
                cwd=str(self.backend_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == 'win32' else 0
            )
            
            # Wait a bit and check if process started successfully
            time.sleep(2)
            if self.backend_process.poll() is not None:
                stderr = self.backend_process.stderr.read()
                print(f"{Colors.FAIL}❌ Backend failed to start: {stderr}{Colors.ENDC}")
                return False
            
            print(f"{Colors.OKGREEN}✅ Backend running on http://localhost:5000{Colors.ENDC}")
            return True
        except Exception as e:
            print(f"{Colors.FAIL}❌ Failed to start backend: {e}{Colors.ENDC}")
            return False
    
    def start_frontend(self):
        """Start Vite frontend dev server."""
        print(f"{Colors.OKBLUE}🚀 Starting frontend server...{Colors.ENDC}")
        
        npm_cmd = 'npm.cmd' if sys.platform == 'win32' else 'npm'
        
        try:
            self.frontend_process = subprocess.Popen(
                [npm_cmd, 'run', 'dev'],
                cwd=str(self.frontend_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == 'win32' else 0
            )
            
            # Wait for frontend to start
            time.sleep(3)
            if self.frontend_process.poll() is not None:
                stderr = self.frontend_process.stderr.read()
                print(f"{Colors.FAIL}❌ Frontend failed to start: {stderr}{Colors.ENDC}")
                return False
            
            print(f"{Colors.OKGREEN}✅ Frontend running on http://localhost:5173{Colors.ENDC}")
            return True
        except Exception as e:
            print(f"{Colors.FAIL}❌ Failed to start frontend: {e}{Colors.ENDC}")
            return False
    
    def open_browser(self):
        """Open browser to frontend URL."""
        print(f"\n{Colors.OKCYAN}🌐 Opening browser...{Colors.ENDC}")
        time.sleep(1)
        webbrowser.open('http://localhost:5173')
    
    def monitor_processes(self):
        """Monitor both processes and handle output."""
        print(f"\n{Colors.OKGREEN}{Colors.BOLD}✨ Application is running!{Colors.ENDC}")
        print(f"{Colors.OKCYAN}   Frontend: http://localhost:5173{Colors.ENDC}")
        print(f"{Colors.OKCYAN}   Backend:  http://localhost:5000{Colors.ENDC}")
        print(f"\n{Colors.WARNING}Press Ctrl+C to stop all servers{Colors.ENDC}\n")
        print("=" * 60)
        
        try:
            while not self.shutdown_flag.is_set():
                # Check if processes are still running
                if self.backend_process and self.backend_process.poll() is not None:
                    print(f"\n{Colors.FAIL}❌ Backend server stopped unexpectedly!{Colors.ENDC}")
                    self.shutdown()
                    break
                
                if self.frontend_process and self.frontend_process.poll() is not None:
                    print(f"\n{Colors.FAIL}❌ Frontend server stopped unexpectedly!{Colors.ENDC}")
                    self.shutdown()
                    break
                
                time.sleep(1)
        except KeyboardInterrupt:
            print(f"\n\n{Colors.OKCYAN}Received shutdown signal...{Colors.ENDC}")
            self.shutdown()
    
    def shutdown(self):
        """Gracefully shutdown all servers."""
        if self.shutdown_flag.is_set():
            return
        
        self.shutdown_flag.set()
        print(f"\n{Colors.OKBLUE}🛑 Stopping servers...{Colors.ENDC}")
        
        # Stop frontend
        if self.frontend_process:
            try:
                if sys.platform == 'win32':
                    subprocess.run(['taskkill', '/F', '/T', '/PID', str(self.frontend_process.pid)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    self.frontend_process.terminate()
                    self.frontend_process.wait(timeout=5)
                print(f"{Colors.OKGREEN}✅ Frontend stopped{Colors.ENDC}")
            except Exception as e:
                print(f"{Colors.WARNING}⚠️  Frontend stop error: {e}{Colors.ENDC}")
        
        # Stop backend
        if self.backend_process:
            try:
                if sys.platform == 'win32':
                    subprocess.run(['taskkill', '/F', '/T', '/PID', str(self.backend_process.pid)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    self.backend_process.terminate()
                    self.backend_process.wait(timeout=5)
                print(f"{Colors.OKGREEN}✅ Backend stopped{Colors.ENDC}")
            except Exception as e:
                print(f"{Colors.WARNING}⚠️  Backend stop error: {e}{Colors.ENDC}")
        
        print(f"\n{Colors.OKGREEN}{Colors.BOLD}👋 Goodbye!{Colors.ENDC}\n")
    
    def run(self):
        """Main execution flow."""
        self.print_banner()
        
        # Check dependencies
        if not self.check_dependencies():
            sys.exit(1)
        
        # Start servers
        if not self.start_backend():
            sys.exit(1)
        
        if not self.start_frontend():
            self.shutdown()
            sys.exit(1)
        
        # Open browser
        self.open_browser()
        
        # Monitor processes
        self.monitor_processes()


if __name__ == '__main__':
    manager = ServerManager()
    
    # Setup signal handlers
    def signal_handler(sig, frame):
        manager.shutdown()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    if sys.platform != 'win32':
        signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        manager.run()
    except Exception as e:
        print(f"{Colors.FAIL}❌ Fatal error: {e}{Colors.ENDC}")
        manager.shutdown()
        sys.exit(1)
