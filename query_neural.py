import subprocess
import json
import os

NOTEBOOK_ID = "95a1aaa3-afef-4185-9aa1-56f9c2ce3dcb"
SOURCE_ID = "e4073aa4-d4db-4992-97e7-db3d634cc82f"

questions = [
    "Explain 'The Physician Agent' (autonomous self-management and healing via local gradient updates) and 'Neural Synthesis / Attention' (Transformer-based multi-signal ensemble weights using Softmax(QK^T/sqrt(d_k))). How are these used in strategy self-healing?",
    "Detail the 3D UI modeling concepts for Alpha tracking: 'Alpha Mirror' (3D WebGL Mesh Delta structural divergence analysis), 'Migration Velocity' (Gradient-based drift tracking across regime transitions), and 'Alpha Decay' (Exponential degradation modeling half-life and Melting surface visualization).",
    "Explain the visual and mathematical representations of: 'Sentiment Influence' (Social Aura volumetric fog), 'Stress Delta' (CVaR fracture cloud modeling), 'Tension Factor' (Inverse correlation strategy coupling), and the 'Regime Transition Sphere' (3D mosaic of market regime states)."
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
        
    with open("neural_context.md", "w", encoding="utf-8") as f:
        f.write(combined)
    print("Done. Wrote to neural_context.md")
