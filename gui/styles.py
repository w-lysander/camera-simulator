"""
GUI 样式定义
"""

# 颜色定义
COLORS = {
    "bg_dark": "#1e1e1e",
    "bg_medium": "#252526",
    "bg_light": "#2d2d30",
    "text_primary": "#ffffff",
    "text_secondary": "#cccccc",
    "text_muted": "#808080",
    "accent": "#007acc",
    "success": "#4caf50",
    "warning": "#ff9800",
    "error": "#f44336",
    "border": "#3c3c3c",
    
    # 层级颜色
    "layer_app": "#4CAF50",
    "layer_fwk": "#2196F3",
    "layer_hal": "#FF9800",
    "layer_drv": "#9C27B0",
    "layer_hw": "#F44336",
}

# 节点状态颜色
STATE_COLORS = {
    "idle": "#808080",
    "processing": "#FFC107",
    "completed": "#4CAF50",
    "error": "#F44336",
}

# 字体配置
FONTS = {
    "title": ("Microsoft YaHei UI", 16, "bold"),
    "subtitle": ("Microsoft YaHei UI", 12, "bold"),
    "body": ("Microsoft YaHei UI", 10),
    "small": ("Microsoft YaHei UI", 9),
    "code": ("Consolas", 10),
    "code_small": ("Consolas", 9),
}

# 尺寸配置
SIZES = {
    "node_width": 150,
    "node_height": 60,
    "node_spacing": 20,
    "padding": 10,
    "border_radius": 8,
    "preferred_row_height": 90,
}
