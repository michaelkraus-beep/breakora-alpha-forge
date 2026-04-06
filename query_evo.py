import subprocess
import json
import os

NOTEBOOK_ID = "95a1aaa3-afef-4185-9aa1-56f9c2ce3dcb"
SOURCE_ID = "e4073aa4-d4db-4992-97e7-db3d634cc82f"

questions = [
    "Explain the 'Hurst Exponent', specifically how H > 0.5 measures trend persistence. How does it function alongside 'FracDiff (Fractional Differentiation)' to achieve both statistical stationarity and memory retention (e.g., d ≈ 0.4) for machine learning feature engineering?",
    "Detail the 'Capacity Surface'. Explain the 3D mapping of AUM (Capital) vs. Net-Alpha decay, and how this is mathematically and visually modeled to determine a strategy's scaling limit.",
    "Explain the 'KS-Test (Drift Audit)' focusing on real-time Kolmogorov-Smirnov testing for statistical execution drift. Furthermore, describe 'HMM (Hidden Markov Models)' for multi-state market regime detection (P(S_t | O_t)) and its role in strategy adaptation."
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
        print(f"Querying {idx}/{len(questions)}...", flush=True)
        ans = ask_nlm(q)
        combined += f"\n\n### Q: {q}\n{ans}"
        
    with open("evo_context.md", "w", encoding="utf-8") as f:
        f.write(combined)
    print("Done. Wrote to evo_context.md")
