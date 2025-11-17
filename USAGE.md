# Fake Gripper Controller 使用指南

## 快速开始

### 方式1：使用快速启动脚本（推荐）
```bash
cd ~/drone_uavgp_ws/src/fake_gripper_controller
./quick_start.sh
```

### 方式2：直接启动
```bash
# 带GUI
roslaunch fake_gripper_controller fake_gripper_controller.launch

# 不带GUI
roslaunch fake_gripper_controller fake_gripper_controller.launch gui:=false
```

## 配置说明

编辑 `config/fake_gripper_config.yaml`:

### 1. 基本角度配置
```yaml
grip_angle: 90.0              # 抓取时的角度
release_angle: 0.0            # 释放时的角度
grip_success_threshold: 60.0  # 判定抓取成功的最小角度
```

### 2. 命令返回结果配置
```yaml
grip_cmd_success: true     # GRIP命令是否返回成功
release_cmd_success: true  # RELEASE命令是否返回成功
```

**测试场景示例**:
- 正常工作: 两者都设为 `true`
- 测试抓取失败: `grip_cmd_success: false`
- 测试释放失败: `release_cmd_success: false`

### 3. 抓取成功模拟
```yaml
simulate_grip_success: true    # 是否模拟抓到球
grip_success_probability: 1.0  # 抓取成功的概率(0.0-1.0)
```

**测试场景示例**:
- 总是成功: `simulate_grip_success: true`, `probability: 1.0`
- 总是失败(空夹): `simulate_grip_success: false`
- 50%成功率: `simulate_grip_success: true`, `probability: 0.5`

## GUI界面说明

### 状态显示区（左侧）
- **● ONLINE/OFFLINE**: 夹爪在线状态指示
- **Current Angle**: 当前夹爪角度(0-180°)
- **Pulse Width**: 对应的脉宽值(500-2500)
- **Current State**: GRIP或RELEASE状态
- **Target Angle**: 目标角度
- **运动状态**: IDLE(静止) 或 MOVING(运动中)
- **进度条**: 角度可视化显示

### 手动控制区
- **🤏 GRIP**: 发送抓取命令
- **🖐️ RELEASE**: 发送释放命令

### 命令历史区（右侧）
显示所有收到的命令，格式:
```
[HH:MM:SS.mmm] COMMAND (Source)
```
- 时间戳精确到毫秒
- 显示命令类型(GRIP/RELEASE)
- 显示命令来源(Manual/Action)

## 测试方法

### 测试1：使用测试客户端
```bash
# 启动控制器
roslaunch fake_gripper_controller fake_gripper_controller.launch

# 新终端运行测试
rosrun fake_gripper_controller test_client.py
```

### 测试2：使用GUI手动控制
1. 启动带GUI的控制器
2. 点击 "GRIP" 按钮
3. 观察状态变化
4. 点击 "RELEASE" 按钮
5. 查看命令历史

### 测试3：使用Python代码
```python
import rospy
import actionlib
from gripper_controller.msg import GripperControlAction, GripperControlGoal

rospy.init_node('test_node')
client = actionlib.SimpleActionClient('gripper_control', GripperControlAction)
client.wait_for_server()

# 发送GRIP命令
goal = GripperControlGoal()
goal.header.stamp = rospy.Time.now()
goal.command = GripperControlGoal.GRIP
client.send_goal(goal)
client.wait_for_result()

result = client.get_result()
print(f"Success: {result.cmd_success}")
```

### 测试4：监控状态话题
```bash
# 持续监控
rostopic echo /gripper_status

# 查看一次
rostopic echo /gripper_status -n 1

# 查看发布频率
rostopic hz /gripper_status
```

## 常见使用场景

### 场景1：正常抓取释放流程
**配置**:
```yaml
grip_cmd_success: true
release_cmd_success: true
simulate_grip_success: true
grip_success_probability: 1.0
```

**预期行为**:
- GRIP命令: 角度变为90°, `cmd_success=true`
- 状态: GRIP_STATE
- RELEASE命令: 角度变为0°, `cmd_success=true`
- 状态: RELEASE_STATE

### 场景2：模拟抓取失败（空夹）
**配置**:
```yaml
grip_cmd_success: true
simulate_grip_success: false  # 关键配置
```

**预期行为**:
- GRIP命令: 角度变为90°, 但`cmd_success=false`
- 日志: "❌ Grip FAILED"

### 场景3：模拟硬件故障
**配置**:
```yaml
grip_cmd_success: false  # 模拟命令失败
release_cmd_success: false
```

**预期行为**:
- 所有命令返回失败
- 日志: "❌ Grip command configured to fail"

### 场景4：概率性成功（真实环境模拟）
**配置**:
```yaml
simulate_grip_success: true
grip_success_probability: 0.7  # 70%成功率
```

**预期行为**:
- 多次抓取，约70%成功，30%失败
- 模拟真实不确定性

## 与真实控制器对接

在你的launch文件中，可以轻松切换:

```xml
<!-- 真实硬件 -->
<include file="$(find gripper_controller)/launch/gripper_controller.launch"/>

<!-- 仿真环境 -->
<include file="$(find fake_gripper_controller)/launch/fake_gripper_controller.launch">
    <arg name="gui" value="true"/>
</include>
```

## 日志级别

修改配置文件:
```yaml
log_interval: 5.0         # 状态日志输出间隔(秒)
verbose_logging: true     # 详细日志开关
```

或在运行时:
```bash
# 设置日志级别为DEBUG
rosservice call /fake_gripper_controller/set_logger_level ros.fake_gripper_controller DEBUG
```

## 故障排除

### 问题1: GUI无法启动
```bash
# 检查tkinter
python3 -c "import tkinter"

# 安装tkinter
sudo apt-get install python3-tk
```

### 问题2: 找不到gripper_controller消息
```bash
# 编译gripper_controller
cd ~/drone_uavgp_ws
catkin_make
source devel/setup.bash
```

### 问题3: Action server连接超时
```bash
# 检查节点是否运行
rosnode list | grep fake_gripper

# 检查Action server
rostopic list | grep gripper_control
```

## 性能参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| status_publish_rate | 1.0 Hz | 状态发布频率 |
| move_duration | 1.0 s | 模拟移动耗时 |
| gui_update_rate | 10.0 Hz | GUI刷新率 |
| log_interval | 5.0 s | 日志输出间隔 |

## 高级用法

### 动态修改参数
```bash
# 修改抓取成功概率
rosparam set /fake_gripper_controller/grip_success_probability 0.5

# 修改日志间隔
rosparam set /fake_gripper_controller/log_interval 1.0

# 重新加载配置
rosservice call /fake_gripper_controller/reload_config
```

### 命令历史分析
GUI会记录所有命令，可用于:
- 调试命令序列
- 统计成功率
- 分析时序

### 集成到自动化测试
```python
# test_gripper_system.py
import rospy
import actionlib
from gripper_controller.msg import GripperControlAction, GripperControlGoal

def test_grip_release_cycle(iterations=10):
    client = actionlib.SimpleActionClient('gripper_control', GripperControlAction)
    client.wait_for_server()
    
    success_count = 0
    for i in range(iterations):
        # GRIP
        goal = GripperControlGoal(command=GripperControlGoal.GRIP)
        client.send_goal_and_wait(goal)
        if client.get_result().cmd_success:
            success_count += 1
        
        rospy.sleep(1)
        
        # RELEASE  
        goal = GripperControlGoal(command=GripperControlGoal.RELEASE)
        client.send_goal_and_wait(goal)
    
    print(f"Success rate: {success_count}/{iterations}")
```

## 相关文档

- [README.md](README.md) - 功能概述和安装
- [gripper_controller](../gripper_controller/README.md) - 真实控制器文档
- [fake_cam_tracker](../fake_cam_tracker/README.md) - 相机模拟器

## 更新日志

- v1.0.0 (2025-11-17): 初始版本
  - 完整模拟真实接口
  - GUI监控界面
  - 灵活配置系统
