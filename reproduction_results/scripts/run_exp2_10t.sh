#!/bin/bash
set -eo pipefail
source /opt/ros/noetic/setup.bash
source /workspace/devel/setup.bash

OUT=/workspace/mc_results_15000m_10trials/exp2_gated_recycle_prune_10t
mkdir -p "$OUT"

cleanup_ros() {
  pkill -x roslaunch 2>/dev/null || true
  pkill -x rosmaster 2>/dev/null || true
  pkill -x roscore 2>/dev/null || true
  pkill -x rosout 2>/dev/null || true
  sleep 2
}

echo "$(date -Iseconds) EXP2_10T_START" | tee -a /workspace/mc_results_15000m_10trials/STATUS.txt
cleanup_ros
roslaunch metrics sim_mc_runs.launch \
  sim:=simple \
  rviz:=false \
  include_cpu_mem_monitor:=true \
  cpu_mem_csv_file:="$OUT/cpu_mem_metrics.csv" \
  mc_config:=mc_exp2_gated_recycle_prune_10t.yaml \
  plan_metrics_csv_directory:="$OUT/" \
  2>&1 | tee "$OUT/stdout.log"
echo "$(date -Iseconds) EXP2_10T_DONE" | tee -a /workspace/mc_results_15000m_10trials/STATUS.txt
