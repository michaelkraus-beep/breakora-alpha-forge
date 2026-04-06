import subprocess
import json
import os

NOTEBOOK_ID = "95a1aaa3-afef-4185-9aa1-56f9c2ce3dcb"
SOURCE_ID = "e4073aa4-d4db-4992-97e7-db3d634cc82f"

questions = [
    "Explain the 'Alpha Discovery Sandbox' (Three-file isolation of train.py, prepare.py, program.md and the Git commit/reset loop). Also explain the concept of 'Meta-Labeling' as a secondary probability layer for signal execution confidence.",
    "Detail the mathematical formulation and significance of the 'GT-Score' (Golden Ticket). Break down the variables (return mean, log of trades z, R^2, downside deviation) and explain its role as a statistical gate alongside the 'DSR' (Deflated Sharpe Ratio) which corrects for selection bias in large trial populations.",
    "Explain 'Slippage & Impact Modeling', particularly the 'Square Root Impact Law' and 'Liquidity Adjusted Slippage'. Furthermore, define 'Monte Carlo Robustness' through 1000-iteration shuffle testing and Bootstrap confidence (Conf_seq) used for eliminating sequence risk."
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
        
    with open("math_context.md", "w", encoding="utf-8") as f:
        f.write(combined)
    print("Done. Wrote to math_context.md")
