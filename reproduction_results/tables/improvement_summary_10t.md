# Gated Improvement Evaluation Summary (10 Paired Seeds, `min_nodes=2000`)

| Metric | Original IA-TIGRIS (n=10) | Improved Gated (n=10) | Change |
| :--- | :---: | :---: | :---: |
| Entropy Reduction (Overall, n=10) | 22.08 ± 7.16% | 23.19 ± 9.18% | +1.11% (wins=6/10, p=0.2035) |
| Entropy Reduction (Low-H0 <= 0.1705, n=5) | 27.88 ± 4.74% | 31.00 ± 4.96% | +3.12% (wins=5/5) |
| Entropy Reduction (High-H0 > 0.1705, n=5) | 16.28 ± 2.96% | 15.37 ± 3.50% | -0.91% (wins=1/5) |
| Recycled Tree Mean Size (after) | 2001 nodes | 1267 nodes | -36.7% |
| Recycled Tree Peak Size (after) | 7547 nodes | 4504 nodes | -40.3% |
| Pre-Recycle Peak Tree Size | 8400 nodes | 5659 nodes | -32.6% |
| Recycle Latency Median / Mean | 141.7 / 234.5 ms | 172.9 / 234.0 ms | +31.2 / -0.6 ms |
| Recycle Latency p90 / Max | 615.1 / 1012.9 ms | 558.6 / 1191.8 ms | -9.2% / +17.7% |
| Gate Activation & Subtrees Pruned | 0 / 279 | 170 / 281 (60.5%) | 45683 pruned (268.7/active) |
