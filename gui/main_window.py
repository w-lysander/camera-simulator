"""
主窗口
"""
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
from typing import Optional

from data.node_data import NODE_DATA, ISP_VERSIONS, DEBUG_METHODS
from simulator.pipeline import PipelineSimulator, PipelineMode
from .styles import COLORS, FONTS
from .pipeline_view import PipelineView
from .node_detail import NodeDetailPanel


class MainWindow:
    """主窗口"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("MTK Camera Pipeline 模拟器")
        self.root.geometry("1500x950")
        self.root.minsize(1300, 800)
        
        # 设置主题
        self._setup_theme()
        
        # 初始化模拟器
        self.simulator = PipelineSimulator("ISP7")
        self.is_running = False
        
        # 创建UI
        self._create_ui()
        
        # 注册回调
        self._register_callbacks()
    
    def _setup_theme(self):
        """设置主题"""
        style = ttk.Style()
        
        # 尝试使用clam主题作为基础
        try:
            style.theme_use("clam")
        except:
            pass
        
        # 配置颜色
        style.configure(".", 
            background=COLORS["bg_medium"],
            foreground=COLORS["text_primary"],
            fieldbackground=COLORS["bg_dark"]
        )
        
        style.configure("TFrame", background=COLORS["bg_medium"])
        style.configure("TLabel", 
            background=COLORS["bg_medium"],
            foreground=COLORS["text_primary"]
        )
        style.configure("TButton",
            background=COLORS["bg_light"],
            foreground=COLORS["text_primary"]
        )
        style.configure("TNotebook", background=COLORS["bg_medium"])
        style.configure("TNotebook.Tab",
            background=COLORS["bg_light"],
            foreground=COLORS["text_primary"],
            padding=[10, 5]
        )
        style.map("TNotebook.Tab",
            background=[("selected", COLORS["accent"])],
            foreground=[("selected", COLORS["text_primary"])]
        )
        
        # 配置LabelFrame
        style.configure("TLabelframe",
            background=COLORS["bg_medium"],
            foreground=COLORS["text_primary"]
        )
        style.configure("TLabelframe.Label",
            background=COLORS["bg_medium"],
            foreground=COLORS["text_primary"]
        )
        
        # Radiobutton
        style.configure("TRadiobutton",
            background=COLORS["bg_medium"],
            foreground=COLORS["text_primary"]
        )
        
        self.root.configure(bg=COLORS["bg_dark"])
    
    def _create_ui(self):
        """创建UI"""
        # 主容器
        main_container = ttk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 顶部工具栏
        self._create_toolbar(main_container)
        
        # 主要内容区域 - 上下分割
        main_paned = ttk.PanedWindow(main_container, orient=tk.VERTICAL)
        main_paned.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 上部区域 (左右分栏)
        upper_frame = ttk.Frame(main_paned)
        main_paned.add(upper_frame, weight=3)
        
        content = ttk.PanedWindow(upper_frame, orient=tk.HORIZONTAL)
        content.pack(fill=tk.BOTH, expand=True)
        
        # 左侧 - Pipeline视图
        left_frame = ttk.Frame(content)
        content.add(left_frame, weight=3)
        self._create_pipeline_view(left_frame)
        
        # 右侧 - 详情面板
        right_frame = ttk.Frame(content)
        content.add(right_frame, weight=2)
        self._create_detail_panel(right_frame)
        
        # 下部区域 - 日志面板
        lower_frame = ttk.Frame(main_paned)
        main_paned.add(lower_frame, weight=1)
        self._create_log_panel(lower_frame)
        
        # 底部状态栏
        self._create_statusbar(main_container)
    
    def _create_toolbar(self, parent):
        """创建工具栏"""
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill=tk.X, pady=5)
        
        # ISP版本选择
        isp_frame = ttk.LabelFrame(toolbar, text="ISP版本")
        isp_frame.pack(side=tk.LEFT, padx=5)
        
        self.isp_var = tk.StringVar(value="ISP7")
        for isp in ["ISP6", "ISP7", "ISP7s"]:
            rb = ttk.Radiobutton(
                isp_frame,
                text=isp,
                value=isp,
                variable=self.isp_var,
                command=self._on_isp_change
            )
            rb.pack(side=tk.LEFT, padx=8, pady=5)
        
        # 流程选择
        flow_frame = ttk.LabelFrame(toolbar, text="流程类型")
        flow_frame.pack(side=tk.LEFT, padx=8)
        
        self.flow_var = tk.StringVar(value="preview")
        ttk.Radiobutton(
            flow_frame, text="📷 预览", value="preview",
            variable=self.flow_var, command=self._on_flow_change
        ).pack(side=tk.LEFT, padx=8, pady=5)
        ttk.Radiobutton(
            flow_frame, text="📸 拍照", value="capture",
            variable=self.flow_var, command=self._on_flow_change
        ).pack(side=tk.LEFT, padx=8, pady=5)
        
        # 单步执行
        step_frame = ttk.LabelFrame(toolbar, text="执行控制")
        step_frame.pack(side=tk.LEFT, padx=8)
        
        self.step_mode_var = tk.BooleanVar(value=False)
        self.step_check = ttk.Checkbutton(
            step_frame, text="前进单步",
            variable=self.step_mode_var,
            command=self._toggle_step_mode
        )
        self.step_check.pack(side=tk.LEFT, padx=5, pady=5)
        
        self.next_step_btn = ttk.Button(
            step_frame, text="⏭ 下一步",
            command=self._next_step,
            state=tk.DISABLED
        )
        self.next_step_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        # 速度控制
        speed_frame = ttk.LabelFrame(toolbar, text="模拟速度")
        speed_frame.pack(side=tk.LEFT, padx=8)
        
        self.speed_var = tk.DoubleVar(value=1.0)
        self.speed_scale = ttk.Scale(
            speed_frame,
            from_=0.2,
            to=3.0,
            orient=tk.HORIZONTAL,
            length=100,
            variable=self.speed_var,
            command=self._on_speed_change
        )
        self.speed_scale.pack(side=tk.LEFT, padx=5, pady=5)
        
        self.speed_label = ttk.Label(
            speed_frame,
            text="1.0x",
            font=FONTS["small"],
            width=5
        )
        self.speed_label.pack(side=tk.LEFT, padx=5)
        
        # 控制按钮
        btn_frame = ttk.Frame(toolbar)
        btn_frame.pack(side=tk.LEFT, padx=15)
        
        self.run_btn = ttk.Button(
            btn_frame, text="▶ 运行模拟",
            command=self._run_simulation
        )
        self.run_btn.pack(side=tk.LEFT, padx=3)
        
        self.stop_btn = ttk.Button(
            btn_frame, text="⏹ 停止",
            command=self._stop_simulation,
            state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT, padx=3)
        
        self.reset_btn = ttk.Button(
            btn_frame, text="🔄 重置",
            command=self._reset_simulation
        )
        self.reset_btn.pack(side=tk.LEFT, padx=3)
        
        self.clear_log_btn = ttk.Button(
            btn_frame, text="🗑 清空日志",
            command=self._clear_log
        )
        self.clear_log_btn.pack(side=tk.LEFT, padx=3)
        
        # 右侧 - ISP信息显示
        info_frame = ttk.Frame(toolbar)
        info_frame.pack(side=tk.RIGHT, padx=10)
        
        self.isp_info_label = ttk.Label(
            info_frame,
            text="",
            font=FONTS["small"]
        )
        self.isp_info_label.pack()
        self._update_isp_info()
    
    def _on_speed_change(self, value):
        """速度变化"""
        speed = float(value)
        self.simulator.set_simulation_speed(speed)
        self.speed_label.config(text=f"{speed:.1f}x")
    
    def _create_pipeline_view(self, parent):
        """创建Pipeline视图"""
        # 标题
        ttk.Label(
            parent,
            text="Pipeline 流程图",
            font=FONTS["subtitle"]
        ).pack(pady=5)
        
        # Pipeline容器
        pipeline_container = ttk.Frame(parent)
        pipeline_container.pack(fill=tk.BOTH, expand=True)
        
        # 垂直滚动条
        v_scroll = ttk.Scrollbar(pipeline_container, orient=tk.VERTICAL)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Pipeline画布
        self.pipeline_view = PipelineView(pipeline_container)
        self.pipeline_view.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 绑定滚动条
        self.pipeline_view.config(yscrollcommand=v_scroll.set)
        v_scroll.config(command=self.pipeline_view.yview)
        
        self.pipeline_view.on_node_click = self._on_node_click
        
        # 图例
        legend_frame = ttk.Frame(parent)
        legend_frame.pack(fill=tk.X, pady=5)
        
        legends = [
            ("⚫ 空闲", "#808080"),
            ("🟡 处理中", "#FFC107"),
            ("🟢 完成", "#4CAF50"),
            ("🔴 错误", "#F44336"),
        ]
        
        for text, color in legends:
            ttk.Label(
                legend_frame,
                text=text,
                font=FONTS["small"]
            ).pack(side=tk.LEFT, padx=15)
    
    def _create_detail_panel(self, parent):
        """创建详情面板"""
        # 标题
        ttk.Label(
            parent,
            text="节点详情",
            font=FONTS["subtitle"]
        ).pack(pady=5)
        
        # 详情面板
        self.detail_panel = NodeDetailPanel(parent)
        self.detail_panel.pack(fill=tk.BOTH, expand=True)
    
    def _create_log_panel(self, parent):
        """创建日志面板"""
        # 标题栏
        title_frame = ttk.Frame(parent)
        title_frame.pack(fill=tk.X)
        
        ttk.Label(
            title_frame,
            text="📋 运行日志 (模拟 logcat 输出)",
            font=FONTS["subtitle"]
        ).pack(side=tk.LEFT, pady=3)
        
        # 自动滚动选项
        self.auto_scroll_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            title_frame,
            text="自动滚动",
            variable=self.auto_scroll_var
        ).pack(side=tk.RIGHT, padx=10)
        
        # 日志文本框
        log_frame = ttk.Frame(parent)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=2)
        
        # 使用Text控件而不是ScrolledText以获得更好的控制
        self.log_text = tk.Text(
            log_frame,
            wrap=tk.NONE,
            font=("Consolas", 9),
            bg="#0c0c0c",
            fg="#00ff00",
            insertbackground="#00ff00",
            selectbackground="#264f78",
            height=8
        )
        
        # 垂直滚动条
        v_scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 水平滚动条
        h_scrollbar = ttk.Scrollbar(log_frame, orient=tk.HORIZONTAL, command=self.log_text.xview)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.log_text.config(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 配置日志颜色标签
        self.log_text.tag_configure("timestamp", foreground="#808080")
        self.log_text.tag_configure("info", foreground="#00ff00")
        self.log_text.tag_configure("start", foreground="#00bfff")
        self.log_text.tag_configure("end", foreground="#90EE90")
        self.log_text.tag_configure("separator", foreground="#FFD700")
        self.log_text.tag_configure("error", foreground="#FF4444")
        self.log_text.tag_configure("node_name", foreground="#FF69B4")
        
        # 初始日志
        self._append_log("[系统] MTK Camera Pipeline 模拟器已启动", "info")
        self._append_log("[系统] 选择流程类型后点击'运行模拟'开始", "info")
    
    def _on_step_wait(self, node_id: str):
        """进入单步等待回调"""
        self.root.after(0, self._enable_next_btn)

    def _enable_next_btn(self):
        """启用下一步按钮"""
        self.next_step_btn.config(state=tk.NORMAL)
        # 也可以让当前节点在视图中闪烁或高亮
        if self.simulator.step_mode:
            self.status_label.config(text="PAUSED: 请点击 [下一步] 继续...")

    def _toggle_step_mode(self):
        """切换单步模式"""
        enabled = self.step_mode_var.get()
        self.simulator.set_step_mode(enabled)
        if not enabled:
            self.next_step_btn.config(state=tk.DISABLED)
        self.status_label.config(text=f"单步模式: {'已开启' if enabled else '已关闭'}")

    def _next_step(self):
        """下一步"""
        self.next_step_btn.config(state=tk.DISABLED)
        self.simulator.next_step()

    def _append_log(self, text: str, tag: str = "info"):
        """添加日志"""
        self.log_text.config(state=tk.NORMAL)
        
        # 根据内容选择颜色
        if ">>>" in text:
            tag = "start"
        elif "<<<" in text:
            tag = "end"
        elif "=====" in text:
            tag = "separator"
        elif "ERROR" in text or "!!!" in text:
            tag = "error"
        
        self.log_text.insert(tk.END, text + "\n", tag)
        
        # 自动滚动
        if self.auto_scroll_var.get():
            self.log_text.see(tk.END)
        
        self.log_text.config(state=tk.DISABLED)
    
    def _clear_log(self):
        """清空日志"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self._append_log("[系统] 日志已清空", "info")
    
    def _on_log(self, log_text: str):
        """日志回调"""
        self.root.after(0, lambda: self._append_log(log_text))
    
    def _create_statusbar(self, parent):
        """创建状态栏"""
        statusbar = ttk.Frame(parent)
        statusbar.pack(fill=tk.X, pady=2)
        
        self.status_label = ttk.Label(
            statusbar,
            text="就绪",
            font=FONTS["small"]
        )
        self.status_label.pack(side=tk.LEFT, padx=10)
        
        self.progress = ttk.Progressbar(
            statusbar,
            mode="determinate",
            length=200
        )
        self.progress.pack(side=tk.LEFT, padx=10)
        
        self.time_label = ttk.Label(
            statusbar,
            text="耗时: --",
            font=FONTS["small"]
        )
        self.time_label.pack(side=tk.RIGHT, padx=10)
    
    def _register_callbacks(self):
        """注册模拟器回调"""
        self.simulator.register_callback(
            "on_node_start",
            self._on_node_start
        )
        self.simulator.register_callback(
            "on_node_complete",
            self._on_node_complete
        )
        self.simulator.register_callback(
            "on_pipeline_complete",
            self._on_pipeline_complete
        )
        self.simulator.register_callback(
            "on_log",
            self._on_log
        )
        self.simulator.register_callback(
            "on_step_wait",
            self._on_step_wait
        )
    
    def _on_isp_change(self):
        """ISP版本变更"""
        isp = self.isp_var.get()
        self.simulator.set_isp_version(isp)
        self.detail_panel.set_isp_version(isp)
        self._update_isp_info()
        self.status_label.config(text=f"已切换到 {isp}")
    
    def _on_flow_change(self):
        """流程类型变更"""
        is_preview = self.flow_var.get() == "preview"
        self.pipeline_view.set_flow(is_preview)
        flow_name = "预览" if is_preview else "拍照"
        self.status_label.config(text=f"已切换到{flow_name}流程")
    
    def _on_node_click(self, node_id: str):
        """节点点击"""
        node = self.simulator.get_node(node_id)
        if node:
            self.detail_panel.show_node(node)
            self.status_label.config(text=f"已选择: {node.chinese_name}")
    
    def _update_isp_info(self):
        """更新ISP信息显示"""
        isp = self.isp_var.get()
        info = ISP_VERSIONS.get(isp, {})
        chips = ", ".join(info.get("chips", [])[:2])
        self.isp_info_label.config(
            text=f"{info.get('name', isp)} | {chips} | {info.get('video_capability', '')}"
        )
    
    def _run_simulation(self):
        """运行模拟"""
        if self.is_running:
            return
        
        self.is_running = True
        self.run_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.pipeline_view.reset_states()
        self.progress["value"] = 0
        
        # 清空日志并添加开始提示
        self._clear_log()
        flow_name = "预览" if self.flow_var.get() == "preview" else "拍照"
        self._append_log(f"[系统] 开始{flow_name}流程模拟 (ISP: {self.isp_var.get()}, 速度: {self.speed_var.get():.1f}x)", "info")
        
        # 获取流程节点数量
        is_preview = self.flow_var.get() == "preview"
        flow = self.simulator.get_preview_flow() if is_preview else self.simulator.get_capture_flow()
        self.total_nodes = len(flow)
        self.processed_nodes = 0
        
        # 异步运行
        def run():
            if is_preview:
                self.simulator.run_preview(self._node_callback)
            else:
                self.simulator.run_capture(self._node_callback)
        
        thread = threading.Thread(target=run)
        thread.daemon = True
        thread.start()
    
    def _node_callback(self, node_id: str, action: str, time_ms: float):
        """节点处理回调"""
        self.processed_nodes += 1
        progress = (self.processed_nodes / self.total_nodes) * 100
        
        # 在主线程更新UI
        self.root.after(0, lambda: self._update_progress(node_id, progress, time_ms))
    
    def _update_progress(self, node_id: str, progress: float, time_ms: float):
        """更新进度"""
        self.progress["value"] = progress
        self.time_label.config(text=f"耗时: {time_ms:.2f}ms")
    
    def _on_node_start(self, node_id: str, action: str):
        """节点开始回调"""
        self.root.after(0, lambda: self._update_node_state(node_id, "processing", action))
    
    def _on_node_complete(self, node_id: str, time_ms: float, action: str):
        """节点完成回调"""
        self.root.after(0, lambda: self._update_node_state(node_id, "completed", 
                                                           f"{action} ({time_ms:.1f}ms)"))
    
    def _update_node_state(self, node_id: str, state: str, message: str):
        """更新节点状态"""
        self.pipeline_view.set_node_state(node_id, state)
        self.status_label.config(text=message)
    
    def _on_pipeline_complete(self, result):
        """Pipeline完成回调"""
        self.root.after(0, lambda: self._finish_simulation(result))
    
    def _finish_simulation(self, result):
        """完成模拟"""
        self.is_running = False
        self.run_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.progress["value"] = 100
        
        mode_name = "预览" if result.mode == PipelineMode.PREVIEW else "拍照"
        self.status_label.config(
            text=f"✅ {mode_name}流程完成 | 总耗时: {result.total_time_ms:.2f}ms | ISP: {result.isp_version}"
        )
        self.time_label.config(text=f"总耗时: {result.total_time_ms:.2f}ms")
    
    def _stop_simulation(self):
        """停止模拟"""
        self.simulator.stop()
        self.is_running = False
        self.run_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_label.config(text="已停止")
    
    def _reset_simulation(self):
        """重置模拟"""
        self.simulator.reset_all_nodes()
        self.pipeline_view.reset_states()
        self.progress["value"] = 0
        self.detail_panel.clear()
        self.status_label.config(text="已重置")
        self.time_label.config(text="耗时: --")
        self._append_log("[系统] 模拟器已重置", "info")
    
    def run(self):
        """运行主窗口"""
        # 居中显示
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"+{x}+{y}")
        
        self.root.mainloop()
