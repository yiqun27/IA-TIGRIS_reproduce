# IA-TIGRIS Reproduction & Improvement Study

Fork of [`ia-tigris/ia-tigris`](https://github.com/ia-tigris/ia-tigris) (upstream commit `20c40963b567772837c1967fb46231bdc24c5751`) for independent reproduction and targeted improvement of:

> B. Moon, N. Suvarna, A. Jong, S. Chatterjee, J. Yuan, M. Cao, and S. Scherer, "IA-TIGRIS: An Incremental and Adaptive Sampling-Based Planner for Online Informative Path Planning," *IEEE Transactions on Robotics*, vol. 42, pp. 1695–1713, 2026, doi: `10.1109/TRO.2026.3672542`.

---

## 1. Environment Setup

- **OS / Virtualization**: Windows 11 + Docker Desktop (`29.10.1`, WSL2 backend)
- **Container Image**: `ipp_planners-ros:latest` (`src/ipp_planners/Dockerfile` + `docker-compose.yml`), Ubuntu 20.04, ROS Noetic
- **CPU**: Intel Core i5-9400F @ 2.90 GHz (6C/6T), 15.9 GB RAM

```bash
# Clone recursively (submodules: src/cpu_monitor, src/trochoids)
git clone --recurse-submodules https://github.com/yiqun27/IA-TIGRIS_reproduce.git
cd IA-TIGRIS_reproduce

# Start container and build in Release mode
cd src/ipp_planners
docker compose up -d ros
docker compose exec -T ros bash -lc "source /opt/ros/noetic/setup.bash && catkin build --no-status -j 2"
```

---

## 2. Modified & Added Files

| File | Purpose |
| :--- | :--- |
| `src/ipp_planners/config/fixed-wing/ia-tigris.yaml` | Align `prune_radius` from repo default `400` to paper Sec. V-A `600` m |
| `src/ipp_planners/config/fixed-wing/tigris.yaml` | Align `prune_radius` from repo default `400` to paper Sec. V-A `600` m |
| `src/ipp_planners/include/ipp_planners/PrimTreeBnB.h` | Guard empty `nodes_to_expand` in `replan_loop()` against `SIGSEGV` when remaining budget `< 0` |
| `src/ipp_metrics/src/ipp_mc_runs_node.cpp` | Add 5 s `last_launch_time` guard + `msg.data < plan.size()` bounds check against stale `/waypoint_num` race |
| `src/ipp_planners/include/ipp_planners/Tigris.h`, `src/ipp_planners/src/Tigris.cpp` | **Improvement (`prune_on_recycle` + `prune_on_recycle_min_nodes`)**: Threshold-gated dominance re-pruning inside `add_children_to_tree()` using safe `kept_children` swap |
| `src/ipp_metrics/config/mc_batch1..3*.yaml`, `mc_exp*.yaml` | Fixed-seed (`n=10`) configs for Table I (`15,000 m`), Sec. V-C1 ablations, and improvement runs |
| `reproduction_results/` | Verified figures, summary tables, unit-test/benchmark logs, and analysis scripts (raw large CSVs excluded via `.gitignore`) |

---

## 3. Verification & Reproduction Commands

```bash
# Inside container `ros`
source /opt/ros/noetic/setup.bash
source /workspace/devel/setup.bash

# Tier 1: Unit tests (66/66 trochoids, 28/28 ipp_planners) & Google Benchmark (Sec. V-C2)
roscore &
/workspace/devel/lib/trochoids/trochoids-test
/workspace/devel/lib/ipp_planners/ipp_planners-test
/workspace/devel/lib/ipp_planners/ipp_planners-benchmark

# Tier 2: Baseline + Ablation (80 trials across 10 fixed seeds at 15,000 m)
roslaunch metrics sim_mc_runs.launch sim:=simple rviz:=false mc_config:=mc_batch1_15000_10t.yaml
roslaunch metrics sim_mc_runs.launch sim:=simple rviz:=false mc_config:=mc_batch2_tigris_15000_10t.yaml
roslaunch metrics sim_mc_runs.launch sim:=simple rviz:=false mc_config:=mc_batch3_norecycle_15000_10t.yaml

# Improvement Evaluation (10 paired trials, min_nodes=2000)
roslaunch metrics sim_mc_runs.launch sim:=simple rviz:=false mc_config:=mc_exp2_gated_recycle_prune_10t.yaml
```

---

## 4. Summary of Results (`15,000 m` Budget, `n = 10` Paired Fixed Seeds)

### Reproduction (`reproduction_results/tables/table1_summary.md`)
- `IA-TIGRIS`: **22.08 ± 7.16%** (95% CI $t$: ±5.12%, Paper Table I: `25.36 ± 2.3%`)
- `IA-TIGRIS (No Recycle)`: **21.02 ± 7.33%** (Paper Sec. V-C1: `23.1 ± 3.3%`; paired diff vs full: `+1.06%`, 8/10 wins)
- `ReASC (primtreebnb)`: **20.74 ± 6.38%** (Paper: `18.37 ± 1.5%`)
- `TIGRIS (No Replan)`: **19.71 ± 7.06%** (Paper: `21.72 ± 1.9%`; paired diff vs full: `+2.37%`, $p=0.0187$)
- `MCTS`: **16.54 ± 5.84%** | `Greedy`: **12.29 ± 6.89%** | `Random`: **6.08 ± 3.27%** | `Coverage`: **4.17 ± 3.35%**
- **Hashmap Microbenchmark (Sec. V-C2)**: `47.00 -> 3.30 ms` (**93.0%**), `65.96 -> 1.21 ms` (**98.2%**).

### Gated Recycle Re-Pruning Improvement (`prune_on_recycle_min_nodes = 2000`, `n = 10` Paired Seeds)
- **Overall Entropy Reduction**: `22.08 ± 7.16%` → **`23.19 ± 9.18%`** (**`+1.11%`**, `6/10` wins, $p=0.2035$)
- **Sparse Low-$H_0$ Maps ($n=5, H_0 \le 0.1705$)**: `27.88 ± 4.74%` → **`31.00 ± 4.96%`** (**`+3.12%`**, **`5/5` wins**)
- **Tree Compaction (`281` recycles vs `279`)**: Mean retained tree `-36.7%` (`2,001 -> 1,267` nodes), Peak retained `-40.3%` (`7,547 -> 4,504` nodes), p90 recycle latency `-9.2%` (`615.1 -> 558.6 ms`), `45,683` dominated subtrees pruned across `60.5%` triggered recycles.
