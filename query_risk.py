import subprocess
import json
import os

NOTEBOOK_ID = "95a1aaa3-afef-4185-9aa1-56f9c2ce3dcb"
SOURCE_ID = "e4073aa4-d4db-4992-97e7-db3d634cc82f"

questions = [
    "Explain the 'Kelly Criterion' as used in the framework, specifically 'Fractional-Kelly position scaling based on dynamic GT-Score'. Additionally, detail 'Volatility Scaling' via 'ATR-based dynamic stop-loss adjustment'.",
    "Explain 'CVaR (Conditional Value at Risk)' as a 'Tail-risk risk-parity gating mechanism at 99% confidence'. Furthermore, detail 'HRP (Hierarchical Risk Parity)', highlighting how 'clustering-based portfolio distribution uses a quasi-diagonalized correlation matrix'.",
    "Detail the 'Signal Quality Index (IC)', specifically focusing on the 'Spearman Rank IC' and how it operates in conjunction with 'real-time decay-line monitoring'."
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
        
    with open("risk_context.md", "w", encoding="utf-8") as f:
        f.write(combined)
    print("Done. Wrote to risk_context.md")
