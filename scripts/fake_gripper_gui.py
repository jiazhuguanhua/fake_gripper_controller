#!/usr/bin/env python3
"""
Fake Gripper Controller GUI
显示模拟夹爪的虚拟状态和命令历史

依赖：tkinter (python3-tk)
安装：sudo apt-get install python3-tk
"""

import rospy
import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
import time
from datetime import datetime

from gripper_controller.msg import GripperStatus, GripperControlGoal
import actionlib


class FakeGripperGUI:
    """模拟夹爪GUI"""
    
    def __init__(self):
        """初始化GUI"""
        self.root = tk.Tk()
        self.root.title("Fake Gripper Controller - Simulation Monitor")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # 数据
        self.current_angle = 0.0
        self.current_pulse = 500
        self.is_moving = False
        self.is_online = True
        self.target_angle = 0.0
        self.state = "RELEASE"
        self.command_history = []
        
        # ROS相关
        self.status_sub = None
        self.action_client = None
        
        # 创建UI
        self.create_widgets()
        
        # 启动ROS订阅线程
        self.ros_thread = threading.Thread(target=self.ros_loop, daemon=True)
        self.ros_thread.start()
        
        # 启动GUI更新
        self.update_gui()
        
    def create_widgets(self):
        """创建UI组件"""
        # 标题
        title_frame = tk.Frame(self.root, bg="#2c3e50", height=60)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)
        
        title_label = tk.Label(
            title_frame, 
            text="🤖 Fake Gripper Controller - Gazebo Simulation", 
            font=("Arial", 18, "bold"),
            bg="#2c3e50",
            fg="white"
        )
        title_label.pack(pady=15)
        
        # 主容器
        main_frame = tk.Frame(self.root, padx=10, pady=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧：状态显示
        left_frame = tk.LabelFrame(main_frame, text="📊 Gripper Status", font=("Arial", 12, "bold"), padx=10, pady=10)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # 在线状态
        self.online_label = tk.Label(left_frame, text="● ONLINE", font=("Arial", 14, "bold"), fg="green")
        self.online_label.pack(pady=10)
        
        # 角度显示
        angle_frame = tk.Frame(left_frame)
        angle_frame.pack(pady=10, fill=tk.X)
        
        tk.Label(angle_frame, text="Current Angle:", font=("Arial", 11)).pack(anchor=tk.W)
        self.angle_label = tk.Label(angle_frame, text="0.0°", font=("Arial", 24, "bold"), fg="#3498db")
        self.angle_label.pack()
        
        # 脉宽显示
        pulse_frame = tk.Frame(left_frame)
        pulse_frame.pack(pady=10, fill=tk.X)
        
        tk.Label(pulse_frame, text="Pulse Width:", font=("Arial", 11)).pack(anchor=tk.W)
        self.pulse_label = tk.Label(pulse_frame, text="500", font=("Arial", 18), fg="#9b59b6")
        self.pulse_label.pack()
        
        # 状态显示
        state_frame = tk.Frame(left_frame)
        state_frame.pack(pady=10, fill=tk.X)
        
        tk.Label(state_frame, text="Current State:", font=("Arial", 11)).pack(anchor=tk.W)
        self.state_label = tk.Label(state_frame, text="RELEASE", font=("Arial", 18, "bold"), fg="#e74c3c")
        self.state_label.pack()
        
        # 目标角度
        target_frame = tk.Frame(left_frame)
        target_frame.pack(pady=10, fill=tk.X)
        
        tk.Label(target_frame, text="Target Angle:", font=("Arial", 11)).pack(anchor=tk.W)
        self.target_label = tk.Label(target_frame, text="0.0°", font=("Arial", 14), fg="#95a5a6")
        self.target_label.pack()
        
        # 运动状态
        self.motion_label = tk.Label(left_frame, text="IDLE", font=("Arial", 12), fg="#7f8c8d")
        self.motion_label.pack(pady=10)
        
        # 可视化进度条
        self.angle_progress = ttk.Progressbar(left_frame, orient=tk.HORIZONTAL, length=300, mode='determinate', maximum=180)
        self.angle_progress.pack(pady=10)
        
        # 手动控制按钮
        control_frame = tk.LabelFrame(left_frame, text="🎮 Manual Control", font=("Arial", 10, "bold"), padx=10, pady=10)
        control_frame.pack(pady=10, fill=tk.X)
        
        btn_frame = tk.Frame(control_frame)
        btn_frame.pack()
        
        self.grip_btn = tk.Button(
            btn_frame, 
            text="🤏 GRIP", 
            font=("Arial", 12, "bold"),
            bg="#27ae60",
            fg="white",
            width=12,
            command=self.send_grip_command
        )
        self.grip_btn.pack(side=tk.LEFT, padx=5)
        
        self.release_btn = tk.Button(
            btn_frame, 
            text="🖐️ RELEASE", 
            font=("Arial", 12, "bold"),
            bg="#e67e22",
            fg="white",
            width=12,
            command=self.send_release_command
        )
        self.release_btn.pack(side=tk.LEFT, padx=5)
        
        # 右侧：命令历史
        right_frame = tk.LabelFrame(main_frame, text="📜 Command History", font=("Arial", 12, "bold"), padx=10, pady=10)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # 命令历史文本框
        self.history_text = scrolledtext.ScrolledText(
            right_frame, 
            width=40, 
            height=25,
            font=("Courier", 10),
            bg="#ecf0f1",
            fg="#2c3e50"
        )
        self.history_text.pack(fill=tk.BOTH, expand=True)
        
        # 清空按钮
        clear_btn = tk.Button(
            right_frame, 
            text="🗑️ Clear History", 
            font=("Arial", 10),
            command=self.clear_history
        )
        clear_btn.pack(pady=5)
        
        # 底部状态栏
        status_bar = tk.Frame(self.root, bg="#34495e", height=30)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        status_bar.pack_propagate(False)
        
        self.status_text = tk.Label(
            status_bar,
            text="🟢 Connected to ROS | Waiting for data...",
            font=("Arial", 9),
            bg="#34495e",
            fg="white",
            anchor=tk.W
        )
        self.status_text.pack(side=tk.LEFT, padx=10)
        
    def ros_loop(self):
        """ROS订阅循环"""
        try:
            # 初始化ROS节点
            rospy.init_node('fake_gripper_gui', anonymous=True)
            
            # 订阅状态话题
            self.status_sub = rospy.Subscriber(
                '/gripper_status',
                GripperStatus,
                self.status_callback,
                queue_size=10
            )
            
            # 创建Action客户端
            self.action_client = actionlib.SimpleActionClient(
                'gripper_control',
                actionlib.msg.TestAction  # 占位，实际使用GripperControlAction
            )
            
            rospy.loginfo("GUI: ROS subscribers initialized")
            
            # 保持ROS循环运行
            rospy.spin()
            
        except Exception as e:
            rospy.logerr(f"GUI ROS loop error: {e}")
    
    def status_callback(self, msg: GripperStatus):
        """状态消息回调"""
        self.is_online = msg.is_online
        
        if msg.is_online:
            self.current_pulse = msg.position
            self.current_angle = self.pulse_to_angle(msg.position)
            self.state = "GRIP" if msg.state == GripperStatus.GRIP_STATE else "RELEASE"
    
    def pulse_to_angle(self, pulse: int) -> float:
        """脉宽转角度"""
        angle = (pulse - 500) / 2000.0 * 180.0
        return max(0, min(180, angle))
    
    def send_grip_command(self):
        """发送抓取命令"""
        self.add_command_to_history("GRIP", "Manual")
        # TODO: 发送Action Goal
        rospy.loginfo("GUI: GRIP command sent")
    
    def send_release_command(self):
        """发送释放命令"""
        self.add_command_to_history("RELEASE", "Manual")
        # TODO: 发送Action Goal
        rospy.loginfo("GUI: RELEASE command sent")
    
    def add_command_to_history(self, command: str, source: str):
        """添加命令到历史"""
        timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]
        record = f"[{timestamp}] {command} ({source})\n"
        
        self.history_text.insert(tk.END, record)
        self.history_text.see(tk.END)
        
        # 限制历史长度
        lines = int(self.history_text.index('end-1c').split('.')[0])
        if lines > 100:
            self.history_text.delete('1.0', '2.0')
    
    def clear_history(self):
        """清空历史"""
        self.history_text.delete('1.0', tk.END)
    
    def update_gui(self):
        """更新GUI显示"""
        try:
            # 更新在线状态
            if self.is_online:
                self.online_label.config(text="● ONLINE", fg="green")
            else:
                self.online_label.config(text="● OFFLINE", fg="red")
            
            # 更新角度显示
            self.angle_label.config(text=f"{self.current_angle:.1f}°")
            self.pulse_label.config(text=f"{self.current_pulse}")
            
            # 更新状态
            if self.state == "GRIP":
                self.state_label.config(text="GRIP", fg="#27ae60")
            else:
                self.state_label.config(text="RELEASE", fg="#e74c3c")
            
            # 更新目标角度
            self.target_label.config(text=f"{self.target_angle:.1f}°")
            
            # 更新运动状态
            if self.is_moving:
                self.motion_label.config(text="⚡ MOVING", fg="#f39c12")
            else:
                self.motion_label.config(text="💤 IDLE", fg="#7f8c8d")
            
            # 更新进度条
            self.angle_progress['value'] = self.current_angle
            
            # 更新状态栏
            self.status_text.config(text=f"🟢 Online | Angle: {self.current_angle:.1f}° | State: {self.state}")
            
        except Exception as e:
            rospy.logerr(f"GUI update error: {e}")
        
        # 每100ms更新一次
        self.root.after(100, self.update_gui)
    
    def run(self):
        """运行GUI"""
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            rospy.loginfo("GUI: Interrupted by user")


if __name__ == "__main__":
    try:
        gui = FakeGripperGUI()
        gui.run()
    except Exception as e:
        print(f"GUI Error: {e}")
        import traceback
        traceback.print_exc()
