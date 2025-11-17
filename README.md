# Fake Gripper Controller

模拟真实夹爪控制器的行为，用于Gazebo仿真环境测试。

## 功能特性

### ✅ 完全模拟真实接口
- **Action Server**: `/gripper_control` (GripperControlAction)
- **Status Publisher**: `/gripper_status` (GripperStatus, 1Hz)
- **命令记录**: 记录所有接收到的指令
- **状态模拟**: 完整模拟夹爪角度、脉宽、运动状态

### 🎮 GUI监控界面
- 实时显示夹爪虚拟状态
- 显示当前角度、脉宽、状态
- 命令历史记录
- 手动控制按钮（GRIP/RELEASE）

### ⚙️ 灵活配置
通过 `config/fake_gripper_config.yaml` 配置：
- 抓取/释放角度
- 命令返回成功/失败
- 抓取成功概率
- GUI开关

## 安装依赖

```bash
# 安装tkinter（GUI依赖）
sudo apt-get install python3-tk

# 编译包
cd ~/drone_uavgp_ws
catkin_make
source devel/setup.bash
```

## 使用方法

### 1. 启动节点（带GUI）
```bash
roslaunch fake_gripper_controller fake_gripper_controller.launch
```

### 2. 启动节点（不带GUI）
```bash
roslaunch fake_gripper_controller fake_gripper_controller.launch gui:=false
```

### 3. 发送测试命令
```bash
# 使用测试客户端
rosrun fake_gripper_controller test_client.py

# 或者使用命令行
rostopic pub /gripper_control/goal gripper_controller/GripperControlActionGoal ...
```

### 4. 监控状态
```bash
rostopic echo /gripper_status
```

## 配置参数

编辑 `config/fake_gripper_config.yaml`:

```yaml
# 夹爪角度参数
grip_angle: 90.0           # 抓取角度(度)
release_angle: 0.0         # 释放角度(度)
grip_success_threshold: 60.0  # 成功判定阈值

# 动作耗时
move_duration: 1.0         # 移动耗时(秒)

# 命令返回结果
grip_cmd_success: true     # 抓取命令是否返回成功
release_cmd_success: true  # 释放命令是否返回成功

# 抓取成功模拟
simulate_grip_success: true   # 是否模拟抓到球
grip_success_probability: 1.0 # 成功概率(0.0-1.0)

# GUI配置
gui_enabled: true          # 启用GUI
gui_update_rate: 10.0      # GUI更新频率(Hz)
```

## 接口定义

### Action: `/gripper_control`

**Goal**:
```python
uint8 GRIP = 1
uint8 RELEASE = 2
std_msgs/Header header
uint8 command  # GRIP or RELEASE
```

**Result**:
```python
bool cmd_success  # true=成功, false=失败
```

**Feedback**:
```python
std_msgs/Header header
int32 gripper_position_deg  # 当前角度
```

### Topic: `/gripper_status`

```python
bool is_online      # 在线状态
int32 position      # 脉宽值(500-2500)
uint8 state         # GRIP_STATE(1) or RELEASE_STATE(2)
```

## GUI功能说明

### 状态显示区
- **Online/Offline**: 夹爪在线状态
- **Current Angle**: 当前角度(0-180°)
- **Pulse Width**: 脉宽值(500-2500)
- **Current State**: GRIP/RELEASE状态
- **Target Angle**: 目标角度
- **Motion Status**: IDLE/MOVING

### 手动控制
- **GRIP按钮**: 发送抓取命令
- **RELEASE按钮**: 发送释放命令

### 命令历史
- 显示所有接收到的命令
- 时间戳精确到毫秒
- 命令来源标识

## 测试场景

### 测试1：正常抓取释放
```yaml
grip_cmd_success: true
release_cmd_success: true
simulate_grip_success: true
grip_success_probability: 1.0
```

### 测试2：抓取失败（未抓到球）
```yaml
grip_cmd_success: true
simulate_grip_success: false  # 模拟空夹
```

### 测试3：命令失败
```yaml
grip_cmd_success: false  # 命令执行失败
```

### 测试4：概率性成功
```yaml
grip_success_probability: 0.7  # 70%成功率
```

## 与真实控制器的对比

| 特性 | 真实控制器 | 模拟控制器 |
|------|-----------|-----------|
| 串口通信 | ✅ 实际硬件 | ❌ 模拟 |
| Action接口 | ✅ 相同 | ✅ 相同 |
| 状态发布 | ✅ 相同 | ✅ 相同 |
| 角度控制 | ✅ 真实舵机 | ✅ 软件模拟 |
| 抓取检测 | ✅ 角度传感器 | ✅ 软件模拟 |
| GUI监控 | ❌ 无 | ✅ 有 |
| 可配置性 | ⚠️ 部分 | ✅ 完全 |

## 集成到仿真

在你的launch文件中：

```xml
<!-- 使用fake_gripper代替真实gripper -->
<include file="$(find fake_gripper_controller)/launch/fake_gripper_controller.launch">
    <arg name="gui" value="true"/>
</include>
```

## 故障排除

### GUI无法启动
```bash
# 检查tkinter是否安装
python3 -c "import tkinter"

# 如果报错，安装tkinter
sudo apt-get install python3-tk
```

### 找不到gripper_controller消息
```bash
# 确保gripper_controller已编译
roscd gripper_controller
catkin_make
source devel/setup.bash
```

### 查看详细日志
```yaml
# 编辑config文件
verbose_logging: true
```

## 开发者信息

- **作者**: ROS Developer
- **版本**: 1.0.0
- **日期**: 2025-11-17
- **依赖**: ROS Noetic, gripper_controller, python3-tk

## License

MIT
