"""
钓鱼脚本 - 图形化配置界面
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
import threading

from config import config_manager, FishConfig
from state_machine import FishStateMachine


class ScrollableFrame(ttk.Frame):
    """可滚动的框架"""
    
    def __init__(self, container, *args, **kwargs):
        super().__init__(container, *args, **kwargs)
        
        canvas = tk.Canvas(self, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.scrollable_frame = ttk.Frame(canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        
        canvas.bind_all("<MouseWheel>", _on_mousewheel)


class ConfigWindow:
    """配置主窗口"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("钓鱼脚本配置 V2.0")
        self.root.geometry("800x650")
        self.root.resizable(True, True)
        
        # 配置
        self.config = config_manager.get()
        
        # 脚本实例
        self.script_thread = None
        self.state_machine = None
        
        # 创建界面
        self.create_widgets()
        self.refresh_ui()
        
        # 窗口居中
        self.center_window()
        
        # 关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
    
    def center_window(self):
        """窗口居中"""
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")
    
    def create_section(self, parent, title, row, col=0, colspan=2):
        """创建分组框"""
        frame = ttk.LabelFrame(parent, text=title, padding="10")
        frame.grid(row=row, column=col, columnspan=colspan, sticky="ew", padx=5, pady=5)
        frame.columnconfigure(1, weight=1)
        return frame
    
    def create_widgets(self):
        """创建界面组件"""
        # 主容器
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill="both", expand=True)
        
        # ==================== 控制栏 ====================
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill="x", pady=(0, 10))
        
        self.start_btn = ttk.Button(control_frame, text="▶ 启动脚本",
                                      command=self.toggle_script, width=12)
        self.start_btn.pack(side="left", padx=5)
        
        self.pause_btn = ttk.Button(control_frame, text="⏸ 暂停",
                                      command=self.pause_script, width=10,
                                      state="disabled")
        self.pause_btn.pack(side="left", padx=5)
        
        self.status_label = ttk.Label(control_frame, text="● 已停止",
                                       foreground="red")
        self.status_label.pack(side="left", padx=10)
        
        # 循环次数显示
        self.loop_label = ttk.Label(control_frame, text="循环: 0")
        self.loop_label.pack(side="right", padx=10)
        
        # ==================== 标签页 ====================
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill="both", expand=True, pady=(0, 10))
        
        # 标签页1: 基础设置
        basic_frame = ScrollableFrame(notebook)
        notebook.add(basic_frame, text="基础设置")
        self.create_basic_settings(basic_frame.scrollable_frame)
        
        # 标签页2: 取色设置
        color_frame = ScrollableFrame(notebook)
        notebook.add(color_frame, text="取色设置")
        self.create_color_settings(color_frame.scrollable_frame)
        
        # 标签页3: 高级设置
        advanced_frame = ScrollableFrame(notebook)
        notebook.add(advanced_frame, text="高级设置")
        self.create_advanced_settings(advanced_frame.scrollable_frame)
        
        # ==================== 底部按钮 ====================
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill="x", pady=(5, 0))
        
        ttk.Button(btn_frame, text="保存配置", command=self.save_config).pack(side="right", padx=5)
        ttk.Button(btn_frame, text="加载配置", command=self.load_config_dialog).pack(side="right", padx=5)
        ttk.Button(btn_frame, text="恢复默认", command=self.reset_config).pack(side="right", padx=5)
        ttk.Button(btn_frame, text="导出配置", command=self.export_config).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="导入配置", command=self.import_config).pack(side="left", padx=5)
    
    def create_basic_settings(self, parent):
        """基础设置"""
        row = 0
        
        # 鱼饵设置
        frame = self.create_section(parent, "🐟 鱼饵设置", row)
        ttk.Label(frame, text="鱼饵位置:", width=12).grid(row=0, column=0, sticky="w")
        self.bait_pos_var = tk.IntVar(value=0)
        bait_frame = ttk.Frame(frame)
        bait_frame.grid(row=0, column=1, sticky="ew")
        for i in range(7):
            text = "自动" if i == 0 else str(i)
            ttk.Radiobutton(bait_frame, text=text, variable=self.bait_pos_var,
                           value=i).pack(side="left", padx=3)
        ttk.Label(frame, text="10级以上建议手动指定",
                 foreground="gray").grid(row=1, column=1, sticky="w")
        row += 1
        
        # 窗口模式
        frame = self.create_section(parent, "🖥️ 显示模式", row)
        ttk.Label(frame, text="显示模式:", width=12).grid(row=0, column=0, sticky="w")
        self.fullscreen_var = tk.IntVar(value=0)
        modes = [(0, "窗口"), (720, "720P"), (1080, "1080P"),
                 (1440, "1440P"), (2160, "4K")]
        mode_frame = ttk.Frame(frame)
        mode_frame.grid(row=0, column=1, sticky="ew")
        for val, text in modes:
            ttk.Radiobutton(mode_frame, text=text, variable=self.fullscreen_var,
                           value=val).pack(side="left", padx=3)
        row += 1
        
        # 间隔设置
        frame = self.create_section(parent, "⏱️ 间隔设置", row)
        ttk.Label(frame, text="按键间隔(ms):", width=12).grid(row=0, column=0, sticky="w")
        self.key_interval_var = tk.IntVar(value=30)
        ttk.Scale(frame, from_=10, to=100, variable=self.key_interval_var,
                 orient="horizontal").grid(row=0, column=1, sticky="ew", padx=5)
        ttk.Label(frame, textvariable=self.key_interval_var, width=4).grid(row=0, column=2)
        
        ttk.Label(frame, text="扫描间隔(ms):", width=12).grid(row=1, column=0, sticky="w")
        self.scan_interval_var = tk.IntVar(value=50)
        ttk.Scale(frame, from_=10, to=200, variable=self.scan_interval_var,
                 orient="horizontal").grid(row=1, column=1, sticky="ew", padx=5)
        ttk.Label(frame, textvariable=self.scan_interval_var, width=4).grid(row=1, column=2)
    
    def create_color_settings(self, parent):
        """取色设置"""
        row = 0
        
        # 全局取色
        frame = self.create_section(parent, "🌍 全局取色", row)
        ttk.Label(frame, text="搜索范围:", width=12).grid(row=0, column=0, sticky="w")
        self.global_range_var = tk.IntVar(value=0)
        for i in range(4):
            ttk.Radiobutton(frame, text=str(i), variable=self.global_range_var,
                           value=i).grid(row=0, column=i+1)
        
        ttk.Label(frame, text="相似度:", width=12).grid(row=1, column=0, sticky="w")
        self.global_sim_var = tk.DoubleVar(value=1.0)
        sim_scale = ttk.Scale(frame, from_=0.5, to=1.0, variable=self.global_sim_var)
        sim_scale.grid(row=1, column=1, columnspan=3, sticky="ew", padx=5)
        self.global_sim_label = ttk.Label(frame, text="1.00", width=4)
        self.global_sim_label.grid(row=1, column=4)
        sim_scale.configure(command=lambda v: self.global_sim_label.configure(
            text=f"{float(v):.2f}"))
        row += 1
        
        # 钓鱼取色
        frame = self.create_section(parent, "🎣 钓鱼取色", row)
        ttk.Label(frame, text="搜索范围:", width=12).grid(row=0, column=0, sticky="w")
        self.fish_range_var = tk.IntVar(value=0)
        for i in range(3):
            ttk.Radiobutton(frame, text=str(i), variable=self.fish_range_var,
                           value=i).grid(row=0, column=i+1)
        
        ttk.Label(frame, text="相似度:", width=12).grid(row=1, column=0, sticky="w")
        self.fish_sim_var = tk.DoubleVar(value=1.0)
        sim_scale = ttk.Scale(frame, from_=0.5, to=1.0, variable=self.fish_sim_var)
        sim_scale.grid(row=1, column=1, columnspan=3, sticky="ew", padx=5)
        self.fish_sim_label = ttk.Label(frame, text="1.00", width=4)
        self.fish_sim_label.grid(row=1, column=4)
        sim_scale.configure(command=lambda v: self.fish_sim_label.configure(
            text=f"{float(v):.2f}"))
        row += 1
        
        # 提示
        tips_frame = ttk.LabelFrame(parent, text="💡 提示", padding="10")
        tips_frame.grid(row=row, column=0, sticky="ew", padx=5, pady=10)
        tips = [
            "范围越大，容错越高，但可能误识别",
            "相似度越低，颜色匹配越宽松",
            "建议从默认值开始，出错了再调整",
            "同时修改两项更容易导致错误",
        ]
        for i, tip in enumerate(tips):
            ttk.Label(tips_frame, text=f"• {tip}", foreground="gray").grid(
                row=i, column=0, sticky="w")
    
    def create_advanced_settings(self, parent):
        """高级设置"""
        row = 0
        
        # 功能开关
        frame = self.create_section(parent, "⚙️ 功能开关", row)
        
        self.recolor_var = tk.IntVar(value=0)
        ttk.Checkbutton(frame, text="钓鱼条重新取色（解决黄标不跟随绿条）",
                       variable=self.recolor_var).grid(row=0, column=0, sticky="w")
        
        self.stuck_key_var = tk.IntVar(value=0)
        ttk.Checkbutton(frame, text="卡按键修复（AD键失灵时自动修复）",
                       variable=self.stuck_key_var).grid(row=1, column=0, sticky="w")
        
        self.debug_var = tk.IntVar(value=0)
        ttk.Checkbutton(frame, text="调试模式（输出详细日志）",
                       variable=self.debug_var).grid(row=2, column=0, sticky="w")
        row += 1
        
        # 日志设置
        frame = self.create_section(parent, "📝 日志设置", row)
        ttk.Label(frame, text="日志路径:", width=10).grid(row=0, column=0, sticky="w")
        self.log_path_var = tk.StringVar(value="fish_debug.log")
        ttk.Entry(frame, textvariable=self.log_path_var, width=40).grid(
            row=0, column=1, sticky="ew", padx=5)
        ttk.Button(frame, text="浏览", command=self.browse_log_path).grid(row=0, column=2)
        row += 1
        
        # 快捷键设置
        frame = self.create_section(parent, "🎮 快捷键", row)
        ttk.Label(frame, text="启动/停止:", width=10).grid(row=0, column=0, sticky="w", pady=2)
        self.start_hotkey_var = tk.StringVar(value="F6")
        ttk.Entry(frame, textvariable=self.start_hotkey_var, width=15).grid(
            row=0, column=1, sticky="w")
        
        ttk.Label(frame, text="暂停/继续:", width=10).grid(row=1, column=0, sticky="w", pady=2)
        self.pause_hotkey_var = tk.StringVar(value="F7")
        ttk.Entry(frame, textvariable=self.pause_hotkey_var, width=15).grid(
            row=1, column=1, sticky="w")
        
        ttk.Label(frame, text="紧急停止:", width=10).grid(row=2, column=0, sticky="w", pady=2)
        self.stop_hotkey_var = tk.StringVar(value="F8")
        ttk.Entry(frame, textvariable=self.stop_hotkey_var, width=15).grid(
            row=2, column=1, sticky="w")
        
        ttk.Label(frame, text="(暂未实现热键监听，仅供配置保存)",
                 foreground="gray").grid(row=3, column=0, columnspan=2, sticky="w")
    
    # ==================== UI 刷新 ====================
    
    def refresh_ui(self):
        """从配置对象刷新界面"""
        self.bait_pos_var.set(self.config.鱼饵位置)
        self.fullscreen_var.set(self.config.全屏模式)
        self.global_range_var.set(self.config.全局取色范围)
        self.global_sim_var.set(self.config.全局取色相似度)
        self.fish_range_var.set(self.config.钓鱼取色范围)
        self.fish_sim_var.set(self.config.钓鱼取色相似度)
        self.recolor_var.set(self.config.钓鱼条重新取色)
        self.stuck_key_var.set(self.config.卡按键修复)
        self.debug_var.set(self.config.调试模式)
        self.log_path_var.set(self.config.日志文件路径)
        self.key_interval_var.set(self.config.按键间隔)
        self.scan_interval_var.set(self.config.扫描间隔)
        self.start_hotkey_var.set(self.config.启动热键)
        self.pause_hotkey_var.set(self.config.暂停热键)
        self.stop_hotkey_var.set(self.config.停止热键)
    
    def get_config_dict(self):
        """从界面获取配置字典"""
        return {
            "鱼饵位置": self.bait_pos_var.get(),
            "全屏模式": self.fullscreen_var.get(),
            "全局取色范围": self.global_range_var.get(),
            "全局取色相似度": self.global_sim_var.get(),
            "钓鱼取色范围": self.fish_range_var.get(),
            "钓鱼取色相似度": self.fish_sim_var.get(),
            "钓鱼条重新取色": self.recolor_var.get(),
            "卡按键修复": self.stuck_key_var.get(),
            "调试模式": self.debug_var.get(),
            "日志文件路径": self.log_path_var.get(),
            "按键间隔": self.key_interval_var.get(),
            "扫描间隔": self.scan_interval_var.get(),
            "启动热键": self.start_hotkey_var.get(),
            "暂停热键": self.pause_hotkey_var.get(),
            "停止热键": self.stop_hotkey_var.get(),
        }
    
    # ==================== 配置操作 ====================
    
    def save_config(self):
        """保存配置"""
        config_manager.update(self.get_config_dict())
        messagebox.showinfo("成功", "配置已保存")
    
    def load_config_dialog(self):
        """加载配置（弹窗确认）"""
        if messagebox.askyesno("确认", "加载配置将覆盖当前设置，确定吗？"):
            config_manager.load()
            self.config = config_manager.get()
            self.refresh_ui()
            messagebox.showinfo("成功", "配置已重新加载")
    
    def reset_config(self):
        """恢复默认"""
        if messagebox.askyesno("确认", "确定要恢复默认配置吗？"):
            self.config = FishConfig()
            self.refresh_ui()
            messagebox.showinfo("成功", "已恢复默认配置")
    
    def export_config(self):
        """导出配置"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            title="导出配置"
        )
        if filename:
            try:
                with open(filename, "w", encoding="utf-8") as f:
                    json.dump(self.get_config_dict(), f, ensure_ascii=False, indent=2)
                messagebox.showinfo("成功", f"配置已导出到 {filename}")
            except Exception as e:
                messagebox.showerror("错误", f"导出失败: {e}")
    
    def import_config(self):
        """导入配置"""
        filename = filedialog.askopenfilename(
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            title="导入配置"
        )
        if filename:
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    data = json.load(f)
                config_manager.update(data)
                self.config = config_manager.get()
                self.refresh_ui()
                messagebox.showinfo("成功", f"配置已从 {filename} 导入")
            except Exception as e:
                messagebox.showerror("错误", f"导入失败: {e}")
    
    def browse_log_path(self):
        """浏览日志路径"""
        path = filedialog.asksaveasfilename(
            defaultextension=".log",
            filetypes=[("日志文件", "*.log"), ("文本文件", "*.txt"), ("所有文件", "*.*")],
            title="选择日志文件"
        )
        if path:
            self.log_path_var.set(path)
    
    # ==================== 脚本控制 ====================
    
    def toggle_script(self):
        """启动/停止脚本"""
        if self.state_machine is None or not self.state_machine.running:
            # 启动
            self._start_script()
        else:
            # 停止
            self._stop_script()
    
    def _start_script(self):
        """启动脚本"""
        # 先保存当前配置
        config_manager.update(self.get_config_dict())
        
        self.state_machine = FishStateMachine()
        self.script_thread = threading.Thread(target=self.state_machine.run, daemon=True)
        self.script_thread.start()
        
        self.start_btn.configure(text="■ 停止脚本")
        self.pause_btn.configure(state="normal")
        self.status_label.configure(text="● 运行中", foreground="green")
    
    def _stop_script(self):
        """停止脚本"""
        if self.state_machine:
            self.state_machine.stop()
        
        self.state_machine = None
        self.script_thread = None
        
        self.start_btn.configure(text="▶ 启动脚本")
        self.pause_btn.configure(state="disabled", text="⏸ 暂停")
        self.status_label.configure(text="● 已停止", foreground="red")
    
    def pause_script(self):
        """暂停/继续脚本"""
        if self.state_machine:
            self.state_machine.toggle_pause()
            if self.state_machine.paused:
                self.pause_btn.configure(text="▶ 继续")
                self.status_label.configure(text="⏸ 已暂停", foreground="orange")
            else:
                self.pause_btn.configure(text="⏸ 暂停")
                self.status_label.configure(text="● 运行中", foreground="green")
    
    def update_loop_count(self):
        """更新循环计数显示"""
        if self.state_machine and self.state_machine.running:
            self.loop_label.configure(text=f"循环: {self.state_machine.loop_count}")
            self.root.after(1000, self.update_loop_count)
    
    def on_close(self):
        """关闭窗口"""
        if self.state_machine and self.state_machine.running:
            if messagebox.askyesno("确认", "脚本正在运行，确定要退出吗？"):
                self._stop_script()
                self.root.destroy()
        else:
            self.root.destroy()
    
    def run(self):
        """运行窗口"""
        self.root.mainloop()


# ===================== 启动入口 =====================

if __name__ == "__main__":
    # 设置DPI感知（Windows）
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass
    
    app = ConfigWindow()
    app.run()