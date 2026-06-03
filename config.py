#配置文件

import json
import os
from dataclasses import dataclass, asdict
from typing import Dict, Any

@dataclass
class FishConfig:
    """钓鱼脚本配置数据类"""
    # 基础配置
    鱼饵位置:int =0
    全屏模式:int =0
    全局取色范围:int =0
    全局取色相似度:float =1.0
    钓鱼取色范围:int =0
    钓鱼取色相似度:float =1.0
    钓鱼条重新取色:int =0
    卡按键修复:int =0
    调试模式:int =0
    日志文件路径:str ="fish_debug.log"
    按键间隔:int =30
    扫描间隔:int =50
    启动热键:str ="f6"
    暂停热键:str ="f7"
    停止热键:str ="f8"

class ConfigManager:
    """配置管理"""
    def __init__(self,config_file:str = "fish_config.json"):
        self.config_file = config_file
        self.config = FishConfig()
        self.load()

    def load(self):
        """加载配置"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file,"r",encoding="utf-8") as f:
                    data =json.load(f)
                    for key,value in data.items():
                        if hasattr(self.config,key):
                            setattr(self.config,key,value)
            except Exception as e:
                print(f"加载配置失败: {e},使用默认配置")

    def save(self):
        """保存配置"""
        try:
            with open(self.config_file,"w",encoding="utf-8") as f:
                json.dump(asdict(self.config),f,ensure_ascii=False,indent=4)
                return True
        except Exception as e:
            print(f"保存配置失败：{e}")
            return False
        
    def get(self) -> FishConfig:
        """获取配置对象"""
        return self.config
    
    def update(self,data:Dict[str,Any]):
        """更新配置"""
        for key,value in data.items():
            if hasattr(self.config,key):
                setattr(self.config,key,value)
        self.save()

config_manager = ConfigManager()