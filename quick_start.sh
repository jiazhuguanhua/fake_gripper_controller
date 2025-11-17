#!/bin/bash
# Fake Gripper Controller 快速启动脚本

echo "========================================="
echo "  Fake Gripper Controller"
echo "  Gazebo Simulation Version"
echo "========================================="
echo ""

# 加载ROS环境
if [ -z "$ROS_DISTRO" ]; then
    source /opt/ros/noetic/setup.bash
    source ~/drone_uavgp_ws/devel/setup.bash
fi

# 检查配置文件
CONFIG_FILE=~/drone_uavgp_ws/src/fake_gripper_controller/config/fake_gripper_config.yaml
if [ ! -f "$CONFIG_FILE" ]; then
    echo "❌ Config file not found: $CONFIG_FILE"
    exit 1
fi

echo "📋 Current Configuration:"
echo "────────────────────────────────────────"
grep -E "grip_angle|release_angle|grip_cmd_success|release_cmd_success|gui_enabled" $CONFIG_FILE | sed 's/^/  /'
echo "────────────────────────────────────────"
echo ""

# 启动选项
echo "Select mode:"
echo "  1) Start with GUI (default)"
echo "  2) Start without GUI"
echo "  3) Run test client"
echo "  4) View current status"
echo ""
read -p "Enter choice [1-4]: " choice

case $choice in
    2)
        echo ""
        echo "🚀 Starting fake gripper controller (no GUI)..."
        roslaunch fake_gripper_controller fake_gripper_controller.launch gui:=false
        ;;
    3)
        echo ""
        echo "🧪 Running test client..."
        rosrun fake_gripper_controller test_client.py
        ;;
    4)
        echo ""
        echo "📊 Current gripper status:"
        rostopic echo /gripper_status -n 1
        ;;
    *)
        echo ""
        echo "🚀 Starting fake gripper controller with GUI..."
        roslaunch fake_gripper_controller fake_gripper_controller.launch
        ;;
esac
