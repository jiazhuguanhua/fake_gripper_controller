#!/usr/bin/env python3
"""
Fake Gripper Controller Node
模拟夹爪控制节点（用于Gazebo仿真）

功能：
- Action Server：处理抓取和释放动作
- 状态发布：1Hz发布夹爪在线状态和位置
- 命令记录：记录接收到的所有指令
- 完全模拟真实gripper_controller的接口和行为

作者：ROS Developer
日期：2025-11-17
版本：1.0.0
"""

import rospy
import threading
import time
import random
from typing import List, Dict
from datetime import datetime

import actionlib
from std_msgs.msg import Header
from gripper_controller.msg import (
    GripperStatus, 
    GripperControlAction, 
    GripperControlGoal, 
    GripperControlResult, 
    GripperControlFeedback
)


class CommandHistory:
    """命令历史记录"""
    
    def __init__(self, max_size: int = 100):
        self.max_size = max_size
        self.commands: List[Dict] = []
        self.lock = threading.Lock()
    
    def add(self, command: str, timestamp: float, success: bool):
        """添加命令记录"""
        with self.lock:
            record = {
                'command': command,
                'timestamp': timestamp,
                'datetime': datetime.fromtimestamp(timestamp).strftime('%H:%M:%S.%f')[:-3],
                'success': success
            }
            self.commands.append(record)
            
            # 保持最大长度
            if len(self.commands) > self.max_size:
                self.commands.pop(0)
    
    def get_recent(self, count: int = 10) -> List[Dict]:
        """获取最近的命令记录"""
        with self.lock:
            return self.commands[-count:]
    
    def get_all(self) -> List[Dict]:
        """获取所有命令记录"""
        with self.lock:
            return self.commands.copy()
    
    def clear(self):
        """清空历史记录"""
        with self.lock:
            self.commands.clear()


class FakeServoController:
    """模拟舵机控制器"""
    
    def __init__(self, config: Dict):
        """初始化模拟舵机控制器"""
        self.grip_angle = config['grip_angle']
        self.release_angle = config['release_angle']
        self.grip_success_threshold = config['grip_success_threshold']
        self.move_duration = config['move_duration']
        
        # 当前状态
        self.current_angle = self.release_angle  # 初始为释放状态
        self.target_angle = self.release_angle
        self.is_moving = False
        self.is_online = True
        
        # 移动线程
        self.move_thread = None
        self.lock = threading.Lock()
    
    def angle_to_pulse(self, angle: float) -> int:
        """将角度转换为脉宽值"""
        angle = max(0, min(180, angle))
        pulse = int(500 + (angle / 180.0) * 2000)
        return pulse
    
    def pulse_to_angle(self, pulse: int) -> float:
        """将脉宽值转换为角度"""
        angle = (pulse - 500) / 2000.0 * 180.0
        return max(0, min(180, angle))
    
    def move_to_angle(self, angle: float) -> bool:
        """移动舵机到指定角度（非阻塞）"""
        with self.lock:
            if self.is_moving:
                rospy.logwarn("⚠️ Servo is already moving")
                return False
            
            self.target_angle = angle
            self.is_moving = True
        
        # 启动移动线程
        self.move_thread = threading.Thread(target=self._simulate_movement)
        self.move_thread.daemon = True
        self.move_thread.start()
        
        return True
    
    def _simulate_movement(self):
        """模拟舵机移动过程"""
        start_angle = self.current_angle
        end_angle = self.target_angle
        start_time = time.time()
        
        while time.time() - start_time < self.move_duration:
            # 线性插值
            progress = (time.time() - start_time) / self.move_duration
            progress = min(1.0, progress)
            
            with self.lock:
                self.current_angle = start_angle + (end_angle - start_angle) * progress
            
            time.sleep(0.01)  # 10ms更新一次
        
        with self.lock:
            self.current_angle = end_angle
            self.is_moving = False
    
    def grip(self) -> bool:
        """执行抓取动作"""
        rospy.loginfo(f"🤏 Executing GRIP action (angle: {self.grip_angle}°)")
        return self.move_to_angle(self.grip_angle)
    
    def release(self) -> bool:
        """执行释放动作"""
        rospy.loginfo(f"🖐️ Executing RELEASE action (angle: {self.release_angle}°)")
        return self.move_to_angle(self.release_angle)
    
    def get_current_angle(self) -> float:
        """获取当前角度"""
        with self.lock:
            return self.current_angle
    
    def get_current_pulse(self) -> int:
        """获取当前脉宽值"""
        return self.angle_to_pulse(self.get_current_angle())
    
    def get_is_moving(self) -> bool:
        """检查是否正在移动"""
        with self.lock:
            return self.is_moving


class FakeGripperControllerNode:
    """模拟夹爪控制节点"""
    
    def __init__(self):
        """初始化节点"""
        rospy.init_node('fake_gripper_controller_node', anonymous=False)
        rospy.loginfo("🤖 Fake Gripper Controller Node Starting...")
        
        # 加载配置参数
        self.load_params()
        
        # 初始化命令历史
        self.cmd_history = CommandHistory()
        
        # 初始化模拟舵机控制器
        config = {
            'grip_angle': self.grip_angle,
            'release_angle': self.release_angle,
            'grip_success_threshold': self.grip_success_threshold,
            'move_duration': self.move_duration
        }
        self.servo = FakeServoController(config)
        
        # 初始化Action Server
        self.action_server = actionlib.SimpleActionServer(
            'gripper_control',
            GripperControlAction,
            self.execute_action,
            False
        )
        
        # 初始化状态发布器
        self.status_pub = rospy.Publisher('gripper_status', GripperStatus, queue_size=1)
        
        # 状态发布定时器
        self.status_timer = rospy.Timer(
            rospy.Duration(1.0 / self.status_publish_rate), 
            self.publish_status
        )
        
        # 启动Action Server
        self.action_server.start()
        
        # 日志计时器
        self.last_log_time = time.time()
        
        rospy.loginfo("✅ Fake Gripper Controller Node initialized successfully")
        rospy.loginfo("🎯 Action server started: /gripper_control")
        rospy.loginfo("📡 Publishing status to: /gripper_status")
        rospy.loginfo(f"🎛️ Grip success: {self.grip_cmd_success}, Release success: {self.release_cmd_success}")
    
    def load_params(self):
        """加载配置参数"""
        self.grip_angle = rospy.get_param('~grip_angle', 90.0)
        self.release_angle = rospy.get_param('~release_angle', 0.0)
        self.grip_success_threshold = rospy.get_param('~grip_success_threshold', 60.0)
        self.move_duration = rospy.get_param('~move_duration', 1.0)
        
        self.grip_cmd_success = rospy.get_param('~grip_cmd_success', True)
        self.release_cmd_success = rospy.get_param('~release_cmd_success', True)
        
        self.simulate_grip_success = rospy.get_param('~simulate_grip_success', True)
        self.grip_success_probability = rospy.get_param('~grip_success_probability', 1.0)
        
        self.status_publish_rate = rospy.get_param('~status_publish_rate', 1.0)
        self.log_interval = rospy.get_param('~log_interval', 5.0)
        self.verbose_logging = rospy.get_param('~verbose_logging', False)
    
    def check_grip_success(self) -> bool:
        """检查抓取是否成功（模拟）"""
        current_angle = self.servo.get_current_angle()
        
        # 基于角度判断
        angle_success = current_angle >= self.grip_success_threshold
        
        # 基于概率判断
        probability_success = random.random() < self.grip_success_probability
        
        # 综合判断
        success = angle_success and probability_success and self.simulate_grip_success
        
        if success:
            rospy.loginfo(f"✅ Grip SUCCESS: angle={current_angle:.1f}° >= threshold={self.grip_success_threshold}°")
        else:
            rospy.logwarn(f"❌ Grip FAILED: angle={current_angle:.1f}°, simulate_success={self.simulate_grip_success}")
        
        return success
    
    def execute_action(self, goal: GripperControlGoal):
        """执行Action请求"""
        timestamp = time.time()
        rospy.loginfo(f"📨 Received gripper action: {goal.command}")
        rospy.loginfo(f"🕐 Goal timestamp: {goal.header.stamp.secs}.{goal.header.stamp.nsecs}")
        
        # 创建反馈和结果消息
        feedback = GripperControlFeedback()
        result = GripperControlResult()
        
        try:
            if goal.command == GripperControlGoal.GRIP:
                rospy.loginfo("🎯 Executing GRIP action...")
                success = self.servo.grip()
                action_name = "GRIP"
                
                # 等待移动完成
                rospy.sleep(self.move_duration + 0.2)
                
                # 检查是否成功抓到球
                if success and self.grip_cmd_success:
                    result.cmd_success = self.check_grip_success()
                else:
                    result.cmd_success = False
                    rospy.logwarn("❌ Grip command configured to fail")
                
                # 记录命令
                self.cmd_history.add("GRIP", timestamp, result.cmd_success)
                
            elif goal.command == GripperControlGoal.RELEASE:
                rospy.loginfo("🖐️ Executing RELEASE action...")
                success = self.servo.release()
                action_name = "RELEASE"
                
                # 释放动作返回配置的成功状态
                result.cmd_success = success and self.release_cmd_success
                
                # 记录命令
                self.cmd_history.add("RELEASE", timestamp, result.cmd_success)
                
            else:
                rospy.logwarn(f"⚠️ Unknown action command: {goal.command}")
                result.cmd_success = False
                self.cmd_history.add(f"UNKNOWN({goal.command})", timestamp, False)
                self.action_server.set_aborted(result)
                return
            
            # 发布反馈
            feedback_count = 0
            while self.servo.get_is_moving() and feedback_count < 100:
                if rospy.is_shutdown() or self.action_server.is_preempt_requested():
                    rospy.loginfo("🛑 Action preempted")
                    self.action_server.set_preempted()
                    return
                
                current_angle = self.servo.get_current_angle()
                feedback.header = Header()
                feedback.header.stamp = rospy.Time.now()
                feedback.header.frame_id = "gripper_base"
                feedback.gripper_position_deg = int(current_angle)
                self.action_server.publish_feedback(feedback)
                
                if self.verbose_logging:
                    rospy.logdebug(f"📊 Feedback: angle={current_angle:.1f}°")
                
                feedback_count += 1
                rospy.sleep(0.05)
            
            # 设置结果
            if result.cmd_success:
                rospy.loginfo(f"✅ {action_name} action completed successfully")
                self.action_server.set_succeeded(result)
            else:
                rospy.logwarn(f"❌ {action_name} action failed")
                self.action_server.set_aborted(result)
                
        except Exception as e:
            rospy.logerr(f"❌ Action execution error: {e}")
            result.cmd_success = False
            self.cmd_history.add("ERROR", timestamp, False)
            self.action_server.set_aborted(result)
    
    def publish_status(self, event):
        """发布夹爪状态（定时器回调）"""
        try:
            status = GripperStatus()
            
            # 模拟在线状态
            status.is_online = self.servo.is_online
            
            if status.is_online:
                # 获取当前位置
                current_pulse = self.servo.get_current_pulse()
                current_angle = self.servo.get_current_angle()
                status.position = current_pulse
                
                # 判断当前状态（根据角度）
                grip_diff = abs(current_angle - self.grip_angle)
                release_diff = abs(current_angle - self.release_angle)
                
                if grip_diff < release_diff:
                    status.state = GripperStatus.GRIP_STATE
                else:
                    status.state = GripperStatus.RELEASE_STATE
            else:
                status.position = -1
                status.state = GripperStatus.RELEASE_STATE
            
            # 发布状态
            self.status_pub.publish(status)
            
            # 定期输出日志
            current_time = time.time()
            if current_time - self.last_log_time > self.log_interval:
                if status.is_online:
                    angle = self.servo.get_current_angle()
                    state_name = "GRIP" if status.state == GripperStatus.GRIP_STATE else "RELEASE"
                    moving = "MOVING" if self.servo.get_is_moving() else "IDLE"
                    rospy.loginfo(f"📊 Status: Online, Pos={status.position} ({angle:.1f}°), State={state_name}, {moving}")
                else:
                    rospy.loginfo("📊 Status: Offline")
                self.last_log_time = current_time
                
        except Exception as e:
            rospy.logerr(f"❌ Status publishing error: {e}")
    
    def get_command_history(self) -> List[Dict]:
        """获取命令历史（供GUI使用）"""
        return self.cmd_history.get_all()
    
    def get_current_state(self) -> Dict:
        """获取当前状态（供GUI使用）"""
        return {
            'angle': self.servo.get_current_angle(),
            'pulse': self.servo.get_current_pulse(),
            'is_moving': self.servo.get_is_moving(),
            'is_online': self.servo.is_online,
            'target_angle': self.servo.target_angle
        }
    
    def shutdown(self):
        """节点关闭清理"""
        rospy.loginfo("🛑 Shutting down Fake Gripper Controller Node...")
        
        if hasattr(self, 'status_timer'):
            self.status_timer.shutdown()
        
        rospy.loginfo("✅ Fake Gripper Controller Node shutdown completed")
    
    def run(self):
        """主运行循环"""
        rospy.loginfo("🚀 Fake Gripper Controller Node running...")
        rospy.loginfo(f"🎯 Grip success threshold: {self.grip_success_threshold}°")
        rospy.loginfo(f"🎲 Grip success probability: {self.grip_success_probability}")
        rospy.loginfo("💡 This is a SIMULATION node for Gazebo")
        rospy.loginfo("  - Send action to /gripper_control")
        rospy.loginfo("  - Monitor status at /gripper_status")
        rospy.loginfo("  - Ctrl+C to stop")
        
        try:
            rospy.spin()
        except KeyboardInterrupt:
            rospy.loginfo("🛑 Interrupted by user")
        finally:
            self.shutdown()


# 全局节点实例（供GUI使用）
_node_instance = None


def get_node_instance():
    """获取节点实例"""
    return _node_instance


if __name__ == "__main__":
    try:
        controller = FakeGripperControllerNode()
        _node_instance = controller
        controller.run()
    except rospy.ROSInterruptException:
        rospy.loginfo("🛑 Fake gripper controller node interrupted")
    except Exception as e:
        rospy.logerr(f"❌ Fake gripper controller node failed: {e}")
