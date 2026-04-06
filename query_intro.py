import subprocess
import json
import os

NOTEBOOK_ID = "95a1aaa3-afef-4185-9aa1-56f9c2ce3dcb"
SOURCE_ID = "e4073aa4-d4db-4992-97e7-db3d634cc82f"

questions = [
    "What is the overarching mission, philosophy, and ultimate goal of the Self-Improving Backtester (SIB)? Explain the concept of the 'Autonomous Alpha Factory'.",
    "Provide a high-level executive summary of the entire system architecture, from the Three-File sandbox to the Walk-Forward evaluation engine.",
    "Summarize how the frontend Hive-Tech Aesthetic integrates with the backend quantitative mathematics to create an institutional-grade MLOps platform.",
    "Describe the 100-step evolutionary goal and the significance of the halfway milestone (Iteration 50) regarding Risk, Portfolio, and Deep Learning Synthesis."
]

def ask_nlm(q):
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONUTF8'] = '1'
    cmd = ["nlm", "query", "notebook", NOTEBOOK_ID, q, "--source-ids", SOURCE_ID]
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if result.returncode == 0:
        data = json.loads(result.stdout)
        return data.get("value", {}).get("answer", "")
    return ""

if __name__ == "__main__":
    combined = ""
    for idx, q in enumerate(questions, 1):
        print(f"Querying {idx}/4...", flush=True)
        ans = ask_nlm(q)
        combined += f"\n\n### Q: {q}\n{ans}"
        
    with open("intro_context.md", "w", encoding="utf-8") as f:
        f.write(combined)
    print("Done. Wrote to intro_context.md")
