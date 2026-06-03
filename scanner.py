"""屏幕扫描与色块识别"""

import numpy as np
from PIL import ImageGrab
from typing import Tuple,Optional,List
import time

class ScreenScanner:
    def __init__(self,win_x:int =0,win_y:int =0,scale_x:float =1.0,scale_y:float =1.0):
        self.win_x=win_x
        self.win_y=win_y  #窗口在屏幕上的坐标
        self.scale_x=scale_x
        self.scale_y=scale_y #屏幕缩放比例

    def real_coord(self,x:int,y:int) -> Tuple[int,int]:
        """将基准坐标转换为实际坐标"""
        real_x=int(x*self.scale_x)+self.win_x
        real_y=int(y*self.scale_y)+self.win_y
        return real_x,real_y
    
    def get_pixel(self,x:int,y:int) -> Tuple[int,int,int]:
        """获取指定位置的像素颜色"""
        real_x,real_y=self.real_coord(x,y)
        try:
            screenshort=ImageGrab.grab(bbox=(real_x,real_y,real_x+1,real_y+1))
            pixel=screenshort.getpixel((0,0))
            if len(pixel)>3:
                return pixel[:3]
            else:
                return pixel
        except:
            return (0,0,0)
        
    def hex_to_rgb(self,hex_color:str) -> Tuple[int,int,int]:
        """十六进制转换为RGB颜色"""
        hex_color=hex_color.lstrip("#")
        return tuple(int(hex_color[i:i+2],16) for i in (0,2,4))
    
    def color_distance(self,c1:Tuple[int,int,int],c2:Tuple[int,int,int]) -> float:
        """计算两种颜色的距离"""
        r1, g1, b1 = c1
        r2, g2, b2 = c2
        dist = np.sqrt((r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2)
        max_dist = np.sqrt(255 ** 2 * 3)
        return dist / max_dist
    
    def check_color(self, x: int, y: int, target_color: str,
                    search_range: int = 0, similarity: float = 1.0) -> bool:
        """
        单点取色：检查指定坐标颜色是否匹配
        """
        real_x, real_y = self.real_coord(x, y)
        target_rgb = self.hex_to_rgb(target_color)
        threshold = 1 - similarity
        
        if search_range > 0:
            for dx in range(-search_range, search_range + 1):
                for dy in range(-search_range, search_range + 1):
                    px, py = real_x + dx, real_y + dy
                    pixel = self._grab_pixel(px, py)
                    if pixel and self.color_distance(pixel, target_rgb) <= threshold:
                        return True
            return False
        else:
            pixel = self._grab_pixel(real_x, real_y)
            if pixel:
                return self.color_distance(pixel, target_rgb) <= threshold
            return False
        
    def _grab_pixel(self, x: int, y: int) -> Optional[Tuple[int, int, int]]:
        """内部方法：获取像素"""
        try:
            screenshot = ImageGrab.grab(bbox=(x, y, x + 1, y + 1))
            pixel = screenshot.getpixel((0, 0))
            return pixel[:3] if len(pixel) > 3 else pixel
        except:
            return None
    
    def multi_check(self, points: List[Tuple], check_type: int = 0) -> bool:
        """多点取色：check_type=0表示全部匹配，check_type=1表示任意匹配"""
        if check_type == 0:
            for point in points:
                x, y, color, rng, sim = point
                if not self.check_color(x, y, color, rng, sim):
                    return False
            return True
        else:
            for point in points:
                x, y, color, rng, sim = point
                if self.check_color(x, y, color, rng, sim):
                    return True
            return False
    
    def grab_region(self, left: int, top: int, right: int, bottom: int) -> np.ndarray:
        """截取指定区域,返回numpy数组"""
        real_left, real_top = self.real_coord(left, top)
        real_right, real_bottom = self.real_coord(right, bottom)
        
        screenshot = ImageGrab.grab(bbox=(real_left, real_top, real_right, real_bottom))
        return np.array(screenshot)