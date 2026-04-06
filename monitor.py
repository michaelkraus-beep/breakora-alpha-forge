import time
import sys

log = r'docs\research\sib\research_log.md'
target = 50

print("Monitoring YOLO Phase Progress...")

while True:
    try:
        with open(log, 'r', encoding='utf-8') as f:
            content = f.read()
        count = content.count('### Expansion Iteration')
        pct = (count / target) * 100
        
        # Build progress bar
        bar_len = 40
        filled = int(bar_len * count // target)
        bar = '█' * filled + '░' * (bar_len - filled)
        
        sys.stdout.write(f"\r{bar} {count}/{target} ({pct:.1f}%)")
        sys.stdout.flush()
        
        if count >= target:
            print("\n\nEvolution loop complete! All 50 iterations extracted.")
            break
            
    except Exception as e:
        pass
        
    time.sleep(5)
