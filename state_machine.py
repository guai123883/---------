"""
钓鱼脚本 - 状态机与主循环
"""

import time
import threading
from typing import Dict, List, Tuple
from dataclasses import dataclass

import pyautogui

from config import config_manager
from scanner import ScreenScanner
from fishing import FishingCore


# 安全开关
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.01


@dataclass
class ColorCheckPoint:
    """取色点配置"""
    name: str
    points: List[Tuple]  # [(x, y, color, range, sim), ...]
    check_type: int = 0  # 0=全部匹配, 1=任一匹配


class FishStateMachine:
    """钓鱼状态机"""
    
    # 状态常量
    STATE_BAIT = 1      # 鱼饵界面
    STATE_HOOK = 2      # 鱼钩界面
    STATE_BITE = 3      # 咬钩
    STATE_FISHING = 4   # 钓鱼中
    STATE_IDLE = 5      # 垂钓中
    
    def __init__(self):
        self.config = config_manager.get()
        self.scanner = ScreenScanner()
        self.fishing_core = FishingCore(self.scanner)
        
        # 状态机变量
        self.current_state = 0
        self.old_state = -1
        self.running = False
        self.paused = False
        
        # 计数器
        self.loop_count = 0
        self.cast_count = 0
        
        # 初始化取色点
        self.color_points = self._init_color_points()
    
    def _init_color_points(self) -> Dict[str, ColorCheckPoint]:
        """初始化所有取色点配置"""
        rng = self.config.全局取色范围
        sim = self.config.全局取色相似度
        fish_rng = self.config.钓鱼取色范围
        fish_sim = self.config.钓鱼取色相似度
        
        return {
            "鱼饵": ColorCheckPoint("鱼饵", [
                (1651, 975, "FFFFFF", rng, sim)
            ]),
            "鱼钩": ColorCheckPoint("鱼钩", [
                (1787, 978, "FFFFFF", rng, sim)
            ]),
            "咬钩": ColorCheckPoint("咬钩", [
                (1815, 970, "FF7C20", max(rng, 1), min(sim, 0.85))
            ]),
            "垂钓": ColorCheckPoint("垂钓", [
                (709, 127, "DFDFDF", rng, sim)
            ]),
            "钓鱼左": ColorCheckPoint("钓鱼左", [
                (526, 138, "DCDCDC", max(rng, 1), min(sim, 0.85))
            ]),
            "钓鱼右": ColorCheckPoint("钓鱼右", [
                (1388, 144, "DCDCDC", max(rng, 1), min(sim, 0.85))
            ]),
            "血条": ColorCheckPoint("血条", [
                (820, 1012, "FFFFFF", rng, sim),
                (840, 1013, "FFFFFF", rng, sim)
            ]),
            "钓鱼准备": ColorCheckPoint("钓鱼准备", [
                (1260, 103, "FFFFFF", rng, sim),
                (1387, 88, "FFFFFF", rng, sim)
            ]),
            "海上钓客": ColorCheckPoint("海上钓客", [
                (135, 50, "DCDCDC", rng, sim),
                (227, 50, "DCDCDC", rng, sim)
            ]),
            "渔具商店": ColorCheckPoint("渔具商店", [
                (135, 50, "DCDCDC", rng, sim),
                (162, 49, "DCDCDC", rng, sim)
            ]),
            "确认弹窗": ColorCheckPoint("确认弹窗", [
                (750, 450, "E8E8E8", rng, sim),
                (1150, 450, "E8E8E8", rng, sim)
            ]),
            "卖出确认": ColorCheckPoint("卖出确认", [
                (700, 200, "FABE94", rng, sim),
                (655, 200, "FCC49F", rng, sim)
            ]),
            "买入确认": ColorCheckPoint("买入确认", [
                (945, 365, "473EEF", rng, sim)
            ]),
            "月卡确认": ColorCheckPoint("月卡确认", [
                (955, 465, "FFFFFF", rng, sim),
                (960, 380, "FFFFFF", rng, sim),
                (980, 370, "FFFFFF", rng, sim)
            ]),
            "鱼饵确认": ColorCheckPoint("鱼饵确认", [
                (1399, 252, "003876", rng, sim),
                (1462, 232, "FAD3FF", rng, min(sim, 0.85)),
                (1690, 880, "D3D3D3", rng, sim)
            ]),
        }
    
    def _check(self, name: str) -> bool:
        """检查取色点"""
        point = self.color_points.get(name)
        if point is None:
            return False
        return self.scanner.multi_check(point.points, point.check_type)
    
    def _relative_click(self, x: int, y: int):
        """相对坐标点击"""
        real_x, real_y = self.scanner.real_coord(x, y)
        pyautogui.click(real_x, real_y)
    
    def _press_key(self, key: str):
        """按键"""
        pyautogui.press(key)
    
    def get_state(self) -> int:
        """获取当前游戏状态"""
        if self._check("鱼饵"):
            return self.STATE_BAIT
        elif self._check("咬钩"):
            return self.STATE_BITE
        elif self._check("垂钓"):
            return self.STATE_IDLE
        elif self._check("钓鱼左") and self._check("钓鱼右"):
            return self.STATE_FISHING
        elif self._check("鱼钩"):
            return self.STATE_HOOK
        else:
            return self.STATE_FISHING
    
    def handle_state(self, state: int):
        """处理当前状态"""
        if state == self.STATE_BAIT:
            self._handle_bait()
        elif state == self.STATE_HOOK:
            self._handle_hook()
        elif state == self.STATE_BITE:
            self._handle_bite()
        elif state == self.STATE_FISHING:
            self._handle_fishing()
        elif state == self.STATE_IDLE:
            self._handle_idle()
    
    def _handle_bait(self):
        """处理鱼饵界面 - 按F抛竿"""
        for _ in range(10):
            if not self._check("鱼饵"):
                break
            self._press_key("f")
            time.sleep(0.25)
            self.cast_count += 1
            
            # 每10次抛竿尝试买卖
            if self.cast_count >= 10:
                self.cast_count = 0
                self._buy_sell()
    
    def _handle_hook(self):
        """处理鱼钩界面 - 等待"""
        # 卡按键修复
        if self.config.卡按键修复:
            self._press_key("a")
            time.sleep(0.1)
            self._press_key("d")
            time.sleep(0.1)
        time.sleep(0.1)
    
    def _handle_bite(self):
        """处理咬钩 - 按F收竿"""
        self._press_key("f")
        time.sleep(0.1)
    
    def _handle_fishing(self):
        """处理钓鱼中 - 绿条跟随"""
        for _ in range(10):
            if self._check("垂钓"):
                break
            
            # 绿条跟随
            key = self.fishing_core.update(None)
            if key != "none":
                pyautogui.keyDown(key)
                time.sleep(0.02)
                pyautogui.keyUp(key)
            
            time.sleep(0.01)
        
        time.sleep(0.1)
    
    def _handle_idle(self):
        """处理垂钓中 - 点击屏幕跳过"""
        for i in range(5):
            if i == 4:
                self._press_key("escape")
            else:
                self._relative_click(960, 980)
            time.sleep(0.25)
            if not self._check("垂钓"):
                break
        self.loop_count += 1
    
    def _buy_sell(self):
        """买卖操作(简化版)"""
        # 打开商店
        self._press_key("m")
        time.sleep(0.5)
        
        # 如果打开了商店
        if self._check("渔具商店"):
            # 点击鱼饵位置
            bait_positions = {
                1: (150, 243), 2: (358, 243), 3: (562, 243),
                4: (150, 483), 5: (358, 483), 6: (562, 483)
            }
            
            pos = self.config.鱼饵位置
            if pos == 0:
                # 自动判断 - 简化处理，使用位置1
                pos = 1
            
            if pos in bait_positions:
                x, y = bait_positions[pos]
                self._relative_click(x, y)
                time.sleep(0.3)
                
                # 确认购买
                if self._check("买入确认"):
                    self._relative_click(945, 365)
                    time.sleep(0.3)
            
            # 关闭商店
            self._press_key("escape")
            time.sleep(0.5)
    
    def run(self):
        """启动主循环"""
        self.running = True
        self.paused = False
        
        print("=" * 50)
        print("  钓鱼脚本已启动")
        print("  F6: 启动/停止  F7: 暂停/继续")
        print("  将鼠标移到屏幕左上角可紧急停止")
        print("=" * 50)
        
        try:
            while self.running:
                if self.paused:
                    time.sleep(0.5)
                    continue
                
                # 获取当前状态
                state = self.get_state()
                
                # 状态变化日志
                if state != self.old_state:
                    if self.config.调试模式:
                        print(f"[状态] {self.old_state} → {state}")
                    self.old_state = state
                
                # 处理状态
                self.handle_state(state)
                
                # 循环间隔
                time.sleep(0.05)
                
        except KeyboardInterrupt:
            print("\n脚本已停止")
        except Exception as e:
            print(f"\n错误: {e}")
        finally:
            self.running = False
    
    def stop(self):
        """停止脚本"""
        self.running = False
    
    def toggle_pause(self):
        """切换暂停状态"""
        self.paused = not self.paused
        state = "已暂停" if self.paused else "已恢复"
        print(f"[{state}]")


def run_script():
    """运行脚本入口"""
    machine = FishStateMachine()
    machine.run()


if __name__ == "__main__":
    run_script()