"""
钓鱼脚本 - 自动钓鱼核心算法
黄标跟随绿条
"""

import numpy as np
from typing import Tuple, Optional
import time


class FishingCore:
    """钓鱼核心控制器"""
    
    # 钓鱼条区域(1080P基准坐标)
    FISH_BAR_LEFT = 608
    FISH_BAR_RIGHT = 1319
    FISH_BAR_TOP = 75
    FISH_BAR_BOTTOM = 600
    
    # 目标颜色
    YELLOW_COLOR = "9FF6FE"   # 黄标
    GREEN_COLOR = "B4D52F"    # 绿条
    
    def __init__(self, scanner):
        self.scanner = scanner
        self.yellow_rgb = scanner.hex_to_rgb(self.YELLOW_COLOR)
        self.green_rgb = scanner.hex_to_rgb(self.GREEN_COLOR)
        
        # 状态
        self.last_key = "none"
        self.last_press_time = 0
        self.scan_interval = 0.05  # 扫描间隔(秒)
        self.last_scan_time = 0
        self.press_interval = 0.03  # 按键间隔(秒)
    
    def update(self, pressed_key) -> str:
        """
        单次更新：扫描并返回需要按的键
        
        Returns:
            "A" / "D" / "none"
        """
        current_time = time.time()
        
        # 控制扫描频率
        if current_time - self.last_scan_time < self.scan_interval:
            return "none"
        
        self.last_scan_time = current_time
        
        # 截取钓鱼条区域
        img = self.scanner.grab_region(
            self.FISH_BAR_LEFT, self.FISH_BAR_TOP,
            self.FISH_BAR_RIGHT, self.FISH_BAR_BOTTOM
        )
        
        if img is None or img.size == 0:
            return "none"
        
        # 找到黄标Y坐标
        yellow_y = self._find_yellow(img)
        if yellow_y is None:
            return self.last_key
        
        # 找到绿条Y范围
        green_min, green_max = self._find_green_range(img)
        if green_min is None or green_max is None:
            return self.last_key
        
        # 判断方向
        if yellow_y < green_min:
            key = "A"
        elif yellow_y > green_max:
            key = "D"
        else:
            key = "none"
        
        self.last_key = key
        return key
    
    def _find_yellow(self, img: np.ndarray) -> Optional[int]:
        """
        找到黄标的Y坐标(中心)
        黄标是亮蓝色小方块
        """
        height, width = img.shape[:2]
        threshold = 60  # 颜色容差
        
        # 采样列
        sample_cols = [width // 4, width // 2, 3 * width // 4]
        
        for y in range(height):
            match_count = 0
            for x in sample_cols:
                pixel = img[y, x, :3]
                diff = np.sum(np.abs(pixel.astype(int) - np.array(self.yellow_rgb)))
                if diff < threshold:
                    match_count += 1
            
            if match_count >= 2:  # 至少2个采样点匹配
                return y
        
        return None
    
    def _find_green_range(self, img: np.ndarray) -> Tuple[Optional[int], Optional[int]]:
        """
        找到绿条的Y坐标范围
        绿条是黄绿色竖直长条
        """
        height, width = img.shape[:2]
        threshold = 40
        center_x = width // 2
        
        green_rows = []
        for y in range(height):
            pixel = img[y, center_x, :3]
            diff = np.sum(np.abs(pixel.astype(int) - np.array(self.green_rgb)))
            if diff < threshold:
                green_rows.append(y)
        
        if not green_rows:
            return None, None
        
        return min(green_rows), max(green_rows)