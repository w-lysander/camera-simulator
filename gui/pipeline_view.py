"""
Pipeline 可视化视图
"""
import tkinter as tk
from tkinter import ttk
from typing import Dict, Optional, Callable, List, Tuple
import math

from data.node_data import NODE_DATA, PREVIEW_FLOW, CAPTURE_FLOW
from .styles import COLORS, FONTS, STATE_COLORS, SIZES


class PipelineView(tk.Canvas):
    """Pipeline 可视化画布"""
    
    # 节点尺寸配置
    NODE_WIDTH = SIZES["node_width"]
    NODE_HEIGHT = SIZES["node_height"]
    NODE_PADDING = SIZES["padding"]
    MIN_NODE_SPACING = SIZES["node_spacing"]
    PREFERRED_ROW_HEIGHT = SIZES["node_height"] + 40
    
    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            bg=COLORS["bg_dark"],
            highlightthickness=0,
            **kwargs
        )
        
        self.nodes: Dict[str, dict] = {}  # 节点图形对象
        self.node_states: Dict[str, str] = {}  # 节点状态
        self.connections: List[int] = []  # 连接线
        self.selected_node: Optional[str] = None
        self.hover_node: Optional[str] = None  # 悬停节点
        self.on_node_click: Optional[Callable] = None
        self.current_flow: List[Tuple[str, str]] = PREVIEW_FLOW
        self.is_preview_mode = True
        
        # 绑定事件
        self.bind("<Configure>", self._on_resize)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Motion>", self._on_motion)
        self.bind("<MouseWheel>", self._on_mousewheel)
        
        # 启用双缓冲减少闪烁
        self.config(borderwidth=0)
        
        # 初始化
        self.after(100, self._draw_pipeline)
    
    def _on_resize(self, event):
        """窗口大小改变"""
        self._draw_pipeline()
    
    def _draw_pipeline(self):
        """绘制Pipeline"""
        self.delete("all")
        self.nodes.clear()
        self.connections.clear()
        
        width = self.winfo_width()
        height = self.winfo_height()
        
        if width < 100 or height < 100:
            return
        
        # 绘制标题
        mode_text = "📷 预览流程 (Preview)" if self.is_preview_mode else "📸 拍照流程 (Capture)"
        self.create_text(
            width // 2, 25,
            text=mode_text,
            font=FONTS["subtitle"],
            fill=COLORS["text_primary"]
        )
        
        # 定义层级及各层行数
        layers = [
            ("APP", "应用层", COLORS["layer_app"]),
            ("FWK", "框架层", COLORS["layer_fwk"]),
            ("HAL", "HAL层", COLORS["layer_hal"]),
            ("DRV", "驱动层", COLORS["layer_drv"]),
            ("HW", "硬件层", COLORS["layer_hw"]),
        ]
        
        # 定义各层行数 - HAL层使用3排显示以避免溢出
        row_counts = {"APP": 1, "FWK": 1, "HAL": 3, "DRV": 1, "HW": 1}
        total_rows = sum(row_counts.values())
        
        # 计算各层垂直布局
        top_margin = 60
        row_height = self.PREFERRED_ROW_HEIGHT
        
        # 绘制层级背景并计算几何布局
        layer_layouts = {}
        current_y = top_margin
        
        for layer_id, layer_name, color in layers:
            num_rows = row_counts.get(layer_id, 1)
            layer_h = num_rows * row_height
            
            # 记录该层起始位置和高度
            layer_layouts[layer_id] = {
                "y_start": current_y,
                "height": layer_h,
                "num_rows": num_rows,
                "color": color
            }
            
            # 层级背景
            self._draw_rounded_rect(
                15, current_y, width - 15, current_y + layer_h - 8,
                radius=10,
                fill=self._adjust_color(color, 0.12),
                outline=self._adjust_color(color, 0.4),
                width=2,
                tags=f"layer_{layer_id}"
            )
            
            # 层级标签 (放在层级垂直中心)
            self.create_text(
                55, current_y + layer_h // 2,
                text=f"{layer_name}\n({layer_id})",
                font=FONTS["small"],
                fill=color,
                anchor=tk.CENTER
            )
            
            current_y += layer_h
        
        # 获取当前流程中的节点
        flow_nodes = [node_id for node_id, _ in self.current_flow]
        
        # 按层分组节点 (保持流程顺序)
        nodes_by_layer = {layer[0]: [] for layer in layers}
        seen = set()
        for node_id in flow_nodes:
            if node_id in seen:
                continue
            seen.add(node_id)
            node_layer = self._get_node_layer(node_id)
            if node_layer and node_layer in nodes_by_layer:
                nodes_by_layer[node_layer].append(node_id)
        
        # 绘制节点 - 改进布局算法 (支持多行)
        for layer_id, layer_name, color in layers:
            config = layer_layouts.get(layer_id)
            if not config: continue
            
            y_start = config["y_start"]
            num_rows = config["num_rows"]
            layer_nodes = nodes_by_layer.get(layer_id, [])
            
            if not layer_nodes:
                continue
            
            # 将节点分配到各行
            import math
            nodes_per_row = math.ceil(len(layer_nodes) / num_rows)
            
            for r in range(num_rows):
                row_nodes = layer_nodes[r * nodes_per_row : (r + 1) * nodes_per_row]
                if not row_nodes:
                    continue
                
                y_center = y_start + r * row_height + row_height // 2
                
                # 计算该行节点位置
                node_count = len(row_nodes)
                available_width = width - 130
                
                spacing = (available_width - node_count * self.NODE_WIDTH) // (node_count + 1)
                start_x = 110 + spacing
                
                for j, node_id in enumerate(row_nodes):
                    x = start_x + j * (self.NODE_WIDTH + spacing) + self.NODE_WIDTH // 2
                    self._draw_node(node_id, x, y_center, color)
        
        # 绘制连接线 (先画线再画节点覆盖)
        self._draw_connections()
        
        # 将节点置于顶层
        self.tag_raise("node")
        
        # 更新滚动区域
        self.config(scrollregion=(0, 0, width, current_y + 50))
    
    def _on_mousewheel(self, event):
        """鼠标滚轮"""
        self.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def _draw_rounded_rect(self, x1, y1, x2, y2, radius=10, **kwargs):
        """绘制圆角矩形 - 使用弧线实现更好的抗锯齿效果"""
        tags = kwargs.pop("tags", "")
        fill = kwargs.pop("fill", "")
        outline = kwargs.pop("outline", "")
        width = kwargs.pop("width", 1)
        
        # 绘制填充
        if fill:
            # 使用多个重叠形状模拟抗锯齿
            points = self._get_rounded_rect_points(x1, y1, x2, y2, radius)
            self.create_polygon(points, fill=fill, outline="", smooth=True, tags=tags)
        
        # 绘制边框
        if outline:
            points = self._get_rounded_rect_points(x1, y1, x2, y2, radius)
            self.create_polygon(points, fill="", outline=outline, width=width, smooth=True, tags=tags)
    
    def _get_rounded_rect_points(self, x1, y1, x2, y2, radius):
        """获取圆角矩形的点"""
        r = radius
        # 生成更多的点以获得更平滑的圆角
        points = []
        
        # 使用贝塞尔曲线的控制点
        points.extend([x1 + r, y1])
        points.extend([x2 - r, y1])
        points.extend([x2, y1])
        points.extend([x2, y1 + r])
        points.extend([x2, y2 - r])
        points.extend([x2, y2])
        points.extend([x2 - r, y2])
        points.extend([x1 + r, y2])
        points.extend([x1, y2])
        points.extend([x1, y2 - r])
        points.extend([x1, y1 + r])
        points.extend([x1, y1])
        
        return points
    
    def _get_node_layer(self, node_id: str) -> Optional[str]:
        """获取节点所属层级"""
        for layer_id, layer_data in NODE_DATA.items():
            if node_id in layer_data.get("nodes", {}):
                return layer_data.get("layer", "")
        return None
    
    def _get_node_info(self, node_id: str) -> Optional[dict]:
        """获取节点信息"""
        for layer_id, layer_data in NODE_DATA.items():
            nodes = layer_data.get("nodes", {})
            if node_id in nodes:
                return nodes[node_id]
        return None
    
    def _draw_node(self, node_id: str, x: int, y: int, color: str):
        """绘制节点 - 改进版本"""
        node_info = self._get_node_info(node_id)
        if not node_info:
            return
        
        w = self.NODE_WIDTH
        h = self.NODE_HEIGHT
        
        # 获取状态颜色
        state = self.node_states.get(node_id, "idle")
        state_color = STATE_COLORS.get(state, color)
        
        # 选中或悬停高亮
        is_selected = node_id == self.selected_node
        is_hover = node_id == self.hover_node
        
        if is_selected:
            outline_width = 3
            outline_color = COLORS["accent"]
        elif is_hover:
            outline_width = 2
            outline_color = self._lighten_color(color, 0.3)
        else:
            outline_width = 2
            outline_color = self._adjust_color(color, 0.6)
        
        # 绘制阴影效果 (模拟抗锯齿)
        shadow_offset = 2
        shadow_points = self._get_rounded_rect_points(
            x - w//2 + shadow_offset, y - h//2 + shadow_offset,
            x + w//2 + shadow_offset, y + h//2 + shadow_offset,
            8
        )
        self.create_polygon(
            shadow_points,
            fill=self._adjust_color("#000000", 0.2),
            outline="",
            smooth=True,
            tags=(f"node_{node_id}", "node_shadow")
        )
        
        # 绘制节点背景
        points = self._get_rounded_rect_points(x - w//2, y - h//2, x + w//2, y + h//2, 8)
        
        # 渐变效果 - 先画深色底
        node_rect = self.create_polygon(
            points,
            fill=self._adjust_color(color, 0.35),
            outline=outline_color,
            width=outline_width,
            smooth=True,
            tags=(f"node_{node_id}", "node")
        )
        
        # 节点名称 - 中文
        chinese_name = node_info.get("chinese_name", node_id)
        if len(chinese_name) > 6:
            chinese_name = chinese_name[:6] + ".."
        
        name_text = self.create_text(
            x, y - 7,
            text=chinese_name,
            font=("Microsoft YaHei UI", 9, "bold"),
            fill=COLORS["text_primary"],
            tags=(f"node_{node_id}", "node")
        )
        
        # 节点英文名
        eng_name = node_info.get("name", node_id)
        if len(eng_name) > 14:
            eng_name = eng_name[:12] + ".."
        
        eng_text = self.create_text(
            x, y + 12,
            text=eng_name,
            font=("Consolas", 8),
            fill=COLORS["text_muted"],
            tags=(f"node_{node_id}", "node")
        )
        
        # 状态指示器 - 使用渐变圆形效果
        indicator_size = 10
        ix, iy = x + w//2 - 14, y - h//2 + 8
        
        # 外圈光晕
        if state == "processing":
            glow = self.create_oval(
                ix - indicator_size//2 - 2, iy - indicator_size//2 - 2,
                ix + indicator_size//2 + 2, iy + indicator_size//2 + 2,
                fill=self._adjust_color(state_color, 0.3),
                outline="",
                tags=(f"node_{node_id}", "node", "glow")
            )
        
        indicator = self.create_oval(
            ix - indicator_size//2, iy - indicator_size//2,
            ix + indicator_size//2, iy + indicator_size//2,
            fill=state_color,
            outline=self._lighten_color(state_color, 0.3),
            width=1,
            tags=(f"node_{node_id}", "node", "indicator")
        )
        
        # 保存节点信息
        self.nodes[node_id] = {
            "x": x,
            "y": y,
            "width": w,
            "height": h,
            "rect": node_rect,
            "name": name_text,
            "eng": eng_text,
            "indicator": indicator,
            "color": color
        }
    
    def _lighten_color(self, color: str, factor: float) -> str:
        """提亮颜色"""
        color = color.lstrip("#")
        r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
        
        r = min(255, int(r + (255 - r) * factor))
        g = min(255, int(g + (255 - g) * factor))
        b = min(255, int(b + (255 - b) * factor))
        
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def _draw_connections(self):
        """绘制连接线"""
        prev_node_id = None
        
        for node_id, action in self.current_flow:
            if prev_node_id and prev_node_id in self.nodes and node_id in self.nodes:
                prev = self.nodes[prev_node_id]
                curr = self.nodes[node_id]
                
                # 计算连接点
                x1, y1 = prev["x"], prev["y"] + prev["height"] // 2
                x2, y2 = curr["x"], curr["y"] - curr["height"] // 2
                
                # 如果同一层，水平连接
                if abs(y1 - y2) < 30:
                    x1 = prev["x"] + prev["width"] // 2
                    x2 = curr["x"] - curr["width"] // 2
                    y2 = y1 = (prev["y"] + curr["y"]) // 2
                
                # 绘制箭头线
                line = self.create_line(
                    x1, y1, x2, y2,
                    fill=COLORS["text_muted"],
                    width=1,
                    arrow=tk.LAST,
                    arrowshape=(8, 10, 5),
                    tags="connection"
                )
                self.connections.append(line)
                
                # 将连接线置于底层
                self.tag_lower("connection")
            
            prev_node_id = node_id
    
    def _adjust_color(self, color: str, factor: float) -> str:
        """调整颜色亮度"""
        # 解析颜色
        color = color.lstrip("#")
        r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
        
        # 调整亮度
        r = min(255, int(r * factor))
        g = min(255, int(g * factor))
        b = min(255, int(b * factor))
        
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def _on_click(self, event):
        """点击事件"""
        clicked_node = None
        
        for node_id, node_data in self.nodes.items():
            x, y = node_data["x"], node_data["y"]
            w, h = node_data["width"], node_data["height"]
            
            if (x - w//2 <= event.x <= x + w//2 and
                y - h//2 <= event.y <= y + h//2):
                clicked_node = node_id
                break
        
        if clicked_node:
            self.select_node(clicked_node)
            if self.on_node_click:
                self.on_node_click(clicked_node)
    
    def _on_motion(self, event):
        """鼠标移动"""
        for node_id, node_data in self.nodes.items():
            x, y = node_data["x"], node_data["y"]
            w, h = node_data["width"], node_data["height"]
            
            if (x - w//2 <= event.x <= x + w//2 and
                y - h//2 <= event.y <= y + h//2):
                self.config(cursor="hand2")
                return
        
        self.config(cursor="")
    
    def select_node(self, node_id: str):
        """选择节点"""
        # 取消之前的选择
        if self.selected_node and self.selected_node in self.nodes:
            old_node = self.nodes[self.selected_node]
            self.itemconfig(
                old_node["rect"],
                outline=old_node["color"],
                width=1
            )
        
        # 新选择
        self.selected_node = node_id
        if node_id in self.nodes:
            new_node = self.nodes[node_id]
            self.itemconfig(
                new_node["rect"],
                outline=COLORS["accent"],
                width=3
            )
    
    def set_node_state(self, node_id: str, state: str):
        """设置节点状态"""
        self.node_states[node_id] = state
        
        if node_id in self.nodes:
            node = self.nodes[node_id]
            state_color = STATE_COLORS.get(state, COLORS["text_muted"])
            self.itemconfig(node["indicator"], fill=state_color)
    
    def reset_states(self):
        """重置所有状态"""
        self.node_states.clear()
        for node_id, node in self.nodes.items():
            self.itemconfig(node["indicator"], fill=STATE_COLORS["idle"])
    
    def set_flow(self, is_preview: bool):
        """设置流程类型"""
        self.is_preview_mode = is_preview
        self.current_flow = PREVIEW_FLOW if is_preview else CAPTURE_FLOW
        self.reset_states()
        self._draw_pipeline()
    
    def highlight_node(self, node_id: str, highlight: bool = True):
        """高亮节点"""
        if node_id in self.nodes:
            node = self.nodes[node_id]
            if highlight:
                self.itemconfig(
                    node["rect"],
                    outline=COLORS["warning"],
                    width=2
                )
            else:
                self.itemconfig(
                    node["rect"],
                    outline=node["color"],
                    width=1
                )
