#!/usr/bin/env bash
# Source this file in every new terminal before using tb3_qlearning_nav:
#
#   cd ~/Documents/tugas_qlearning
#   source env.sh
_this_file="${BASH_SOURCE[0]:-$0}"
_project_dir="$(cd "$(dirname "$_this_file")" && pwd)"

source /opt/ros/jazzy/setup.bash

if [ -f "$HOME/turtlebot3_ws/install/setup.bash" ]; then
  source "$HOME/turtlebot3_ws/install/setup.bash"
fi

if [ -f "$_project_dir/ros2_ws/install/setup.bash" ]; then
  source "$_project_dir/ros2_ws/install/setup.bash"
else
  echo "[env.sh] ros2_ws/install/ belum ada. Jalankan dulu:" >&2
  echo "         cd ros2_ws && colcon build --symlink-install" >&2
fi

if ros2 pkg prefix tb3_qlearning_nav >/dev/null 2>&1; then
  echo "[env.sh] siap: $(ros2 pkg prefix tb3_qlearning_nav)"
else
  echo "[env.sh] paket tb3_qlearning_nav belum terdeteksi; cek build." >&2
fi

unset _this_file _project_dir
