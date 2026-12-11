# Improvement Evaluation Summary (Option 1: Recycle-Time Dominance Re-Pruning)

Paired comparison on Trials 1-3 (`15,000 m` budget, `prune_radius = 600 m`):

| Metric | Original IA-TIGRIS (Trials 1-3) | Improved (`prune_on_recycle=true`) | Change |
| :--- | :---: | :---: | :---: |
| Entropy Reduction (Mean ± Std) | 23.46 ± 10.68% | 24.37 ± 10.23% | +0.91% |
| Trial 1 (`H0=0.0810`, Low) | 34.76% | 34.02% | -0.74% |
| Trial 2 (`H0=0.1370`, Med) | 22.09% | 25.45% | +3.35% |
| Trial 3 (`H0=0.3028`, High) | 13.53% | 13.64% | +0.11% |
| Recycled Tree Mean Size (after, n=84) | 1672 nodes | 1183 nodes | -29.3% |
| Recycled Tree Peak Size (after, n=84) | 7547 nodes | 3420 nodes | -54.7% |
| Peak Pre-Recycle Tree Size | 8387 nodes | 6142 nodes | -26.8% |
| Recycle Latency Median / Mean (n=84) | 58.8 / 195.6 ms | 184.8 / 216.4 ms | +125.9 / +20.8 ms |
| Recycle Latency 90th Pct / Max (n=84) | 652.7 / 1012.9 ms | 477.3 / 658.2 ms | -26.9% / -35.0% |
| Dominated Subtrees Pruned (Total / Mean) | 0 | 16825 (200.3/recycle) | — |
