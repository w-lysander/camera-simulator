"""
节点状态和定义
"""
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
import time


class NodeState(Enum):
    """节点状态"""
    IDLE = "idle"           # 空闲
    PROCESSING = "processing"  # 处理中
    COMPLETED = "completed"    # 完成
    ERROR = "error"           # 错误


@dataclass
class NodeMetrics:
    """节点性能指标"""
    process_count: int = 0          # 处理次数
    total_time_ms: float = 0        # 总处理时间
    avg_time_ms: float = 0          # 平均处理时间
    last_time_ms: float = 0         # 上次处理时间
    error_count: int = 0            # 错误次数
    buffer_usage: int = 0           # Buffer使用量
    
    def update(self, time_ms: float):
        self.process_count += 1
        self.total_time_ms += time_ms
        self.avg_time_ms = self.total_time_ms / self.process_count
        self.last_time_ms = time_ms


@dataclass
class Node:
    """Pipeline 节点"""
    id: str                          # 节点ID
    name: str                        # 节点名称
    chinese_name: str                # 中文名称
    layer: str                       # 所属层级
    description: str = ""            # 功能描述
    code_path: str = ""              # 代码路径
    state: NodeState = NodeState.IDLE
    color: str = "#808080"           # 显示颜色
    isp_diff: Dict[str, str] = field(default_factory=dict)  # ISP版本差异
    debug_tips: List[str] = field(default_factory=list)      # 调试提示
    metrics: NodeMetrics = field(default_factory=NodeMetrics)
    
    # 模拟处理时间 (ms)
    process_time: Dict[str, float] = field(default_factory=lambda: {
        "ISP6": 10,
        "ISP7": 8,
        "ISP7s": 6
    })
    
    def process(self, isp_version: str = "ISP7") -> float:
        """模拟处理"""
        self.state = NodeState.PROCESSING
        # 获取该ISP版本的处理时间
        base_time = self.process_time.get(isp_version, 10)
        # 添加一点随机波动
        import random
        actual_time = base_time * (0.8 + random.random() * 0.4)
        self.metrics.update(actual_time)
        self.state = NodeState.COMPLETED
        return actual_time
    
    def reset(self):
        """重置状态"""
        self.state = NodeState.IDLE


class NodeFactory:
    """节点工厂"""
    
    @staticmethod
    def create_from_data(node_id: str, node_data: dict, layer_color: str) -> Node:
        """从数据创建节点"""
        return Node(
            id=node_id,
            name=node_data.get("name", node_id),
            chinese_name=node_data.get("chinese_name", ""),
            layer=node_data.get("layer", ""),
            description=node_data.get("description", ""),
            code_path=node_data.get("code_path", ""),
            color=layer_color,
            isp_diff=node_data.get("isp_diff", {}),
            debug_tips=node_data.get("debug_tips", [])
        )
