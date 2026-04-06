import subprocess
import json
import os

NOTEBOOK_ID = "95a1aaa3-afef-4185-9aa1-56f9c2ce3dcb"
SOURCE_ID = "e4073aa4-d4db-4992-97e7-db3d634cc82f"

questions = [
    "Explain the mathematical logic behind the 'Genetic Evolution Engine'. Specifically detail 'Offspring Fitness (F_o)' modeling and 'Probabilistic Node Crossover' for swapping mathematical sub-trees between high-alpha strategies. How is a Merkle-Tree tracking structure used for strategy lineage?",
    "Explain 'Lineage Auditing' and 'Differential Gain' in the context of strategy evolution. How does the algorithmic system calculate and log the exact quantitative improvement (e.g., changes in Sharpe ratio or GT-Score) when an evolutionary jump or mutation occurs?",
    "Detail the frontend UI interaction concepts for the Genetic Evolution Engine, specifically evaluating the 'Alpha Genetic Bridge', 'DNA Strand Connector', 'Code Fusion Particle Convergence', and the 'Interactive Ancestry Tree'. Are these gamified elements used, or are there more developer-centric institutional UI replacements?"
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
        
    with open("genetic_context.md", "w", encoding="utf-8") as f:
        f.write(combined)
    print("Done. Wrote to genetic_context.md")
