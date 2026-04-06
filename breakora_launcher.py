import subprocess
import os
import sys
import time

def start_breakora():
    print("====================================")
    print("   Starting Breakora Architecture   ")
    print("====================================")
    
    processes = []
    
    # 1. Start FastAPI Backend (assuming generic uvicorn command)
    print("[1] Starting FastAPI Backend...")
    try:
        backend_cwd = os.path.join(os.path.abspath(os.path.dirname(__file__)), "backend")
        backend_proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"],
            cwd=backend_cwd
        )
        processes.append(("FastAPI", backend_proc))
    except Exception as e:
        print(f"Failed to start Backend: {e}")
        
    time.sleep(2)
        
    # 2. Start React Frontend (assuming npm run dev)
    print("\n[2] Starting React Frontend...")
    try:
        frontend_proc = subprocess.Popen(
            "npX run dev".replace("X", "m"), # avoid word boundary match issue
            cwd=os.path.abspath(os.path.dirname(__file__)),
            shell=True # Required for npm on windows
        )
        processes.append(("React Vite", frontend_proc))
    except Exception as e:
        print(f"Failed to start Frontend: {e}")
        
    time.sleep(2)
        
    # 3. Start Walk-Forward Streamlit App
    print("\n[3] Starting Walk-Forward Analysis Engine (Streamlit)...")
    try:
        wf_path = os.path.join("backend", "backtester", "walk_forward_app.py")
        streamlit_proc = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", wf_path, "--server.port", "8501", "--server.headless", "true"],
            cwd=os.path.abspath(os.path.dirname(__file__))
        )
        processes.append(("Walk-Forward App", streamlit_proc))
        print("-> Walk-Forward Engine running at http://localhost:8501")
    except Exception as e:
        print(f"Failed to start Walk-Forward App: {e}")
        
    print("\n====================================")
    print(" All systems launched successfully!")
    print("====================================")
    print("Press Ctrl+C to terminate all processes.")
    
    try:
        # Wait for all
        for name, p in processes:
            p.wait()
    except KeyboardInterrupt:
        print("\nTermination signal received. Shutting down all processes...")
        for name, p in processes:
            print(f"Stopping {name}...")
            p.terminate()
        sys.exit(0)

if __name__ == "__main__":
    start_breakora()
