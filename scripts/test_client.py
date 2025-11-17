#!/usr/bin/env python3
"""
Test Client for Fake Gripper Controller
测试客户端
"""

import rospy
import actionlib
from gripper_controller.msg import GripperControlAction, GripperControlGoal


def test_grip():
    """测试抓取"""
    client = actionlib.SimpleActionClient('gripper_control', GripperControlAction)
    
    rospy.loginfo("Waiting for action server...")
    client.wait_for_server()
    
    rospy.loginfo("Sending GRIP command...")
    goal = GripperControlGoal()
    goal.header.stamp = rospy.Time.now()
    goal.command = GripperControlGoal.GRIP
    
    client.send_goal(goal)
    client.wait_for_result()
    
    result = client.get_result()
    rospy.loginfo(f"Result: {result.cmd_success}")
    
    return result.cmd_success


def test_release():
    """测试释放"""
    client = actionlib.SimpleActionClient('gripper_control', GripperControlAction)
    
    rospy.loginfo("Waiting for action server...")
    client.wait_for_server()
    
    rospy.loginfo("Sending RELEASE command...")
    goal = GripperControlGoal()
    goal.header.stamp = rospy.Time.now()
    goal.command = GripperControlGoal.RELEASE
    
    client.send_goal(goal)
    client.wait_for_result()
    
    result = client.get_result()
    rospy.loginfo(f"Result: {result.cmd_success}")
    
    return result.cmd_success


if __name__ == '__main__':
    try:
        rospy.init_node('test_gripper_client')
        
        print("=" * 50)
        print("  Fake Gripper Controller Test Client")
        print("=" * 50)
        print("\n1. Testing GRIP...")
        grip_success = test_grip()
        print(f"   GRIP result: {'SUCCESS' if grip_success else 'FAILED'}\n")
        
        rospy.sleep(2)
        
        print("2. Testing RELEASE...")
        release_success = test_release()
        print(f"   RELEASE result: {'SUCCESS' if release_success else 'FAILED'}\n")
        
        print("=" * 50)
        print("  Test Complete!")
        print("=" * 50)
        
    except rospy.ROSInterruptException:
        rospy.loginfo("Test interrupted")
