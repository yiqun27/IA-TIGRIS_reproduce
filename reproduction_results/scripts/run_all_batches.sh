#!/bin/bash
set -eo pipefail
source /opt/ros/noetic/setup.bash
source /workspace/devel/setup.bash

OUT=/workspace/mc_results_15000m_10trials
mkdir -p "$OUT/batch1_all6" "$OUT/batch2_tigris_noreplan" "$OUT/batch3_norecycle"

cleanup_ros() {
  pkill -x roslaunch 2>/dev/null || true
  pkill -x rosmaster 2>/dev/null || true
  pkill -x roscore 2>/dev/null || true
  pkill -x rosout 2>/dev/null || true
  sleep 2
}

echo "$(date -Iseconds) BATCH1_START" | tee -a "$OUT/STATUS.txt"
cleanup_ros
roslaunch metrics sim_mc_runs.launch \
  sim:=simple \
  rviz:=false \
  include_cpu_mem_monitor:=true \
  cpu_mem_csv_file:="$OUT/batch1_all6/cpu_mem_metrics.csv" \
  mc_config:=mc_batch1_15000_10t.yaml \
  plan_metrics_csv_directory:="$OUT/batch1_all6/" \
  2>&1 | tee "$OUT/batch1_all6/stdout.log"
echo "$(date -Iseconds) BATCH1_DONE" | tee -a "$OUT/STATUS.txt"

echo "$(date -Iseconds) BATCH2_START" | tee -a "$OUT/STATUS.txt"
cleanup_ros
roslaunch metrics sim_mc_runs.launch \
  sim:=simple \
  rviz:=false \
  include_cpu_mem_monitor:=true \
  cpu_mem_csv_file:="$OUT/batch2_tigris_noreplan/cpu_mem_metrics.csv" \
  mc_config:=mc_batch2_tigris_15000_10t.yaml \
  plan_metrics_csv_directory:="$OUT/batch2_tigris_noreplan/" \
  2>&1 | tee "$OUT/batch2_tigris_noreplan/stdout.log"
echo "$(date -Iseconds) BATCH2_DONE" | tee -a "$OUT/STATUS.txt"

echo "$(date -Iseconds) BATCH3_START" | tee -a "$OUT/STATUS.txt"
cleanup_ros
roslaunch metrics sim_mc_runs.launch \
  sim:=simple \
  rviz:=false \
  include_cpu_mem_monitor:=true \
  cpu_mem_csv_file:="$OUT/batch3_norecycle/cpu_mem_metrics.csv" \
  mc_config:=mc_batch3_norecycle_15000_10t.yaml \
  plan_metrics_csv_directory:="$OUT/batch3_norecycle/" \
  2>&1 | tee "$OUT/batch3_norecycle/stdout.log"
echo "$(date -Iseconds) BATCH3_DONE" | tee -a "$OUT/STATUS.txt"
echo "$(date -Iseconds) ALL_DONE" | tee -a "$OUT/STATUS.txt"
