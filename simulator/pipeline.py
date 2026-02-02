"""
Pipeline 模拟器核心逻辑
"""
import time
import threading
import random
from datetime import datetime
from typing import List, Dict, Callable, Optional
from dataclasses import dataclass, field
from enum import Enum

from .nodes import Node, NodeState, NodeFactory
from data.node_data import NODE_DATA, PREVIEW_FLOW, CAPTURE_FLOW


class PipelineMode(Enum):
    """Pipeline 模式"""
    PREVIEW = "preview"
    CAPTURE = "capture"


@dataclass
class PipelineResult:
    """Pipeline 执行结果"""
    mode: PipelineMode
    isp_version: str
    total_time_ms: float
    node_times: Dict[str, float]
    success: bool
    error_message: str = ""
    logs: List[str] = field(default_factory=list)


# 模拟日志模板
LOG_TEMPLATES = {
    "camera_app": [
        "CameraApp: onCreate() called",
        "CameraApp: Initializing camera module...",
        "CameraApp: Surface created, size={width}x{height}",
    ],
    "camera2_api": [
        "Camera2: openCamera(cameraId={camera_id})",
        "Camera2: CameraDevice.StateCallback.onOpened()",
        "Camera2: createCaptureSession() with {stream_count} streams",
    ],
    "camera_service": [
        "CameraService: connect(clientPackageName={pkg})",
        "CameraService: validateClientPermissionsLocked() OK",
        "CameraService: makeClient() -> Camera3Device",
    ],
    "camera_provider_manager": [
        "CameraProviderManager: getCameraCharacteristics()",
        "CameraProviderManager: getDeviceVersion() = {version}",
        "CameraProviderManager: isHiddenPhysicalCamera() = false",
    ],
    "camera_provider": [
        "MtkCam/Provider: ICameraProvider::getCameraDeviceInterface()",
        "MtkCam/Provider: Creating CameraDevice3Impl...",
        "MtkCam/Provider: Camera opened, id={camera_id}",
    ],
    "pipeline_model": [
        "MtkCam/Pipeline: configurePipeline() enter",
        "MtkCam/Pipeline: buildPipelineNodes() count={node_count}",
        "MtkCam/Pipeline: PipelineContext created, mode={mode}",
    ],
    "p1_node": [
        "MtkCam/P1Node: config() TG={tg_w}x{tg_h}",
        "MtkCam/P1Node: RRZO config {rrz_w}x{rrz_h} fmt=0x{fmt:04x}",
        "MtkCam/P1Node: start streaming, fps={fps}",
        "MtkCam/P1Node: deque frame #{frame}, ts={ts}us",
    ],
    "p2_streaming_node": [
        "MtkCam/P2Streaming: onRequestProcess() reqNo={req}",
        "MtkCam/P2Streaming: NR3D={nr3d}, EIS={eis}",
        "MtkCam/P2Streaming: process done, cost={cost}ms",
    ],
    "p2_capture_node": [
        "MtkCam/P2Capture: processFrame() frameNo={frame}",
        "MtkCam/P2Capture: MFNR={mfnr}, AINR={ainr}",
        "MtkCam/P2Capture: RAW->YUV done, cost={cost}ms",
    ],
    "3a_hal": [
        "MtkCam/3A: doAE() iso={iso}, exp={exp}us, gain={gain}x",
        "MtkCam/3A: doAWB() CT={ct}K, gain=({r},{g},{b})",
        "MtkCam/3A: doAF() pos={pos}, fv={fv}, state={state}",
    ],
    "feature_pipe": [
        "MtkCam/Feature: processCapture() enter",
        "MtkCam/Feature: MFNR frames={frames}, blend...",
        "MtkCam/Feature: Feature processing done, cost={cost}ms",
    ],
    "jpeg_node": [
        "MtkCam/Jpeg: encode() size={w}x{h}, quality={q}",
        "MtkCam/Jpeg: HW encoder start...",
        "MtkCam/Jpeg: encode done, output={size}KB, cost={cost}ms",
    ],
    "fd_node": [
        "MtkCam/FD: detect() input {w}x{h}",
        "MtkCam/FD: found {count} faces",
        "MtkCam/FD: face[0] rect=({x},{y},{fw},{fh}), score={score}",
    ],
    "isp_driver": [
        "mtk_camsys: ISP HW init, version=0x{ver:08x}",
        "mtk_camsys: P1 DMA config, IMGO={imgo}, RRZO={rrzo}",
        "mtk_camsys: IRQ: SOF #{frame}, ts={ts}",
    ],
    "seninf_driver": [
        "seninf: MIPI config, lanes={lanes}, rate={rate}Mbps",
        "seninf: CSI-2 RX start, VC={vc}",
        "seninf: sync signal detected, fmt=RAW{bits}",
    ],
    "sensor_driver": [
        "imgsensor: probe sensor, i2c_addr=0x{addr:02x}",
        "imgsensor: read sensor ID = 0x{id:04x}",
        "imgsensor: set shutter={shutter}, gain={gain}",
    ],
    "image_sensor": [
        "Sensor: power on sequence start",
        "Sensor: MCLK={mclk}MHz, MIPI={lanes}lane",
        "Sensor: streaming on, {w}x{h}@{fps}fps",
    ],
    "isp_hardware": [
        "ISP HW: processing frame #{frame}",
        "ISP HW: P1 done, latency={lat}us",
        "ISP HW: DMA transfer complete, size={size}bytes",
    ],
}


class PipelineSimulator:
    """MTK Camera Pipeline 模拟器"""
    
    def __init__(self, isp_version: str = "ISP7"):
        self.isp_version = isp_version
        self.nodes: Dict[str, Node] = {}
        self.is_running = False
        self.current_mode: Optional[PipelineMode] = None
        self.simulation_speed = 1.0  # 模拟速度倍率
        self.logs: List[str] = []  # 运行日志
        self.frame_counter = 0
        self.step_mode = False
        self.step_event = threading.Event()
        self.callbacks: Dict[str, List[Callable]] = {
            "on_node_start": [],
            "on_node_complete": [],
            "on_pipeline_complete": [],
            "on_log": [],  # 新增日志回调
            "on_error": [],
            "on_step_wait": [] # 新增等待单步回调
        }
        self._init_nodes()
    
    def _init_nodes(self):
        """初始化所有节点"""
        for layer_id, layer_data in NODE_DATA.items():
            layer_color = layer_data.get("color", "#808080")
            nodes = layer_data.get("nodes", {})
            for node_id, node_data in nodes.items():
                node = NodeFactory.create_from_data(node_id, node_data, layer_color)
                node.layer = layer_data.get("layer", "")
                self.nodes[node_id] = node
    
    def set_isp_version(self, version: str):
        """设置ISP版本"""
        if version in ["ISP6", "ISP7", "ISP7s"]:
            self.isp_version = version
    
    def get_node(self, node_id: str) -> Optional[Node]:
        """获取节点"""
        return self.nodes.get(node_id)
    
    def get_all_nodes(self) -> Dict[str, Node]:
        """获取所有节点"""
        return self.nodes
    
    def register_callback(self, event: str, callback: Callable):
        """注册回调"""
        if event in self.callbacks:
            self.callbacks[event].append(callback)
    
    def _emit(self, event: str, *args, **kwargs):
        """触发回调"""
        for callback in self.callbacks.get(event, []):
            try:
                callback(*args, **kwargs)
            except Exception as e:
                print(f"Callback error: {e}")
    
    def reset_all_nodes(self):
        """重置所有节点状态"""
        for node in self.nodes.values():
            node.reset()
    
    def run_preview(self, callback: Optional[Callable] = None) -> PipelineResult:
        """运行预览流程"""
        return self._run_pipeline(PipelineMode.PREVIEW, PREVIEW_FLOW, callback)
    
    def run_capture(self, callback: Optional[Callable] = None) -> PipelineResult:
        """运行拍照流程"""
        return self._run_pipeline(PipelineMode.CAPTURE, CAPTURE_FLOW, callback)
    
    def set_simulation_speed(self, speed: float):
        """设置模拟速度 (0.1 - 3.0)"""
        self.simulation_speed = max(0.1, min(3.0, speed))
    
    def _generate_log(self, node_id: str) -> List[str]:
        """生成模拟日志"""
        templates = LOG_TEMPLATES.get(node_id, [])
        if not templates:
            return []
        
        logs = []
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self.frame_counter += 1
        
        # 生成随机参数
        params = {
            "width": random.choice([1920, 3840, 4000]),
            "height": random.choice([1080, 2160, 3000]),
            "camera_id": random.randint(0, 3),
            "pkg": "com.mediatek.camera",
            "version": "3.7",
            "stream_count": random.randint(2, 4),
            "node_count": random.randint(5, 10),
            "mode": "PREVIEW" if self.current_mode == PipelineMode.PREVIEW else "CAPTURE",
            "tg_w": random.choice([4000, 4624, 4080]),
            "tg_h": random.choice([3000, 3468, 3060]),
            "rrz_w": random.choice([1920, 1280, 2560]),
            "rrz_h": random.choice([1080, 720, 1440]),
            "fmt": random.choice([0x2200, 0x2201, 0x2100]),
            "fmt_val": random.choice([0x2200, 0x2201, 0x2100]), # Added for safety if string formatting fails
            "fps": random.choice([30, 60, 24]),
            "frame": self.frame_counter,
            "ts": int(time.time() * 1000000) % 10000000,
            "req": self.frame_counter,
            "nr3d": "ON" if random.random() > 0.3 else "OFF",
            "eis": "ON" if random.random() > 0.5 else "OFF",
            "cost": random.randint(5, 30),
            "mfnr": "ON" if random.random() > 0.3 else "OFF",
            "ainr": "ON" if random.random() > 0.5 else "OFF",
            "iso": random.choice([100, 200, 400, 800, 1600]),
            "exp": random.randint(10000, 33333),
            "gain": round(random.uniform(1.0, 8.0), 1),
            "ct": random.choice([2800, 4000, 5500, 6500]),
            "r": round(random.uniform(1.0, 2.5), 2),
            "g": 1.0,
            "b": round(random.uniform(1.0, 2.5), 2),
            "pos": random.randint(100, 500),
            "fv": random.randint(1000, 9999),
            "state": random.choice(["FOCUSED", "SEARCHING", "PASSIVE"]),
            "frames": random.randint(4, 8),
            "w": random.choice([4000, 4624, 4080]),
            "h": random.choice([3000, 3468, 3060]),
            "q": random.choice([85, 90, 95]),
            "size": random.randint(2000, 8000),
            "count": random.randint(0, 3),
            "x": random.randint(100, 500),
            "y": random.randint(100, 500),
            "fw": random.randint(200, 400),
            "fh": random.randint(200, 400),
            "score": random.randint(70, 99),
            "ver": random.randint(0x60000000, 0x70000000),
            "imgo": "ON",
            "rrzo": "ON",
            "lanes": random.choice([2, 4]),
            "rate": random.choice([1500, 2000, 2500]),
            "vc": 0,
            "bits": random.choice([10, 12, 14]),
            "addr": random.choice([0x10, 0x20, 0x34, 0x6C]),
            "id": random.choice([0x0766, 0x0890, 0x0586, 0x5035]),
            "shutter": random.randint(100, 1000),
            "mclk": random.choice([24, 26]),
            "lat": random.randint(100, 500),
        }
        
        # 选择1-3条日志
        selected = random.sample(templates, min(len(templates), random.randint(1, 3)))
        
        for template in selected:
            try:
                log_msg = template.format(**params)
                full_log = f"[{timestamp}] {log_msg}"
                logs.append(full_log)
            except Exception as e:
                # print(f"Format error: {e}")
                pass
        
        return logs
    
    def _run_pipeline(self, mode: PipelineMode, flow: List, 
                      callback: Optional[Callable] = None) -> PipelineResult:
        """执行Pipeline"""
        self.is_running = True
        self.current_mode = mode
        self.reset_all_nodes()
        self.logs.clear()
        self.frame_counter = 0
        
        node_times: Dict[str, float] = {}
        total_time = 0.0
        
        # 开始日志
        start_log = f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] ========== Pipeline Start ({mode.value}) =========="
        self.logs.append(start_log)
        self._emit("on_log", start_log)
        
        try:
            for node_id, action in flow:
                if not self.is_running:  # 检查是否被停止
                    break
                    
                node = self.nodes.get(node_id)
                if not node:
                    continue
                
                # 生成开始日志
                start_time = time.time()
                log_start = f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] >>> {node.chinese_name} ({node.name}) - {action}"
                self.logs.append(log_start)
                self._emit("on_log", log_start)
                
                # 单步模式处理
                if self.step_mode:
                    self.step_event.clear()
                    wait_log = f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] 等待单步指令 - {node.chinese_name}..."
                    self._emit("on_log", wait_log)
                    self._emit("on_step_wait", node_id)
                    self.step_event.wait()
                    if not self.is_running: break

                # 通知节点开始
                self._emit("on_node_start", node_id, action)
                
                # 模拟生成详细日志
                detail_logs = self._generate_log(node_id)
                for log in detail_logs:
                    self.logs.append(log)
                    self._emit("on_log", log)
                    time.sleep(0.15 / self.simulation_speed)  # 日志输出间隔
                
                # 模拟处理
                process_time = node.process(self.isp_version)
                node_times[node_id] = process_time
                total_time += process_time
                
                # 模拟处理延迟 (根据速度调整)
                delay = (process_time / 1000.0 * 0.5) / self.simulation_speed
                time.sleep(delay)
                
                # 生成完成日志
                log_end = f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] <<< {node.chinese_name} done ({process_time:.1f}ms)"
                self.logs.append(log_end)
                self._emit("on_log", log_end)
                
                # 通知节点完成
                self._emit("on_node_complete", node_id, process_time, action)
                
                # 自定义回调
                if callback:
                    callback(node_id, action, process_time)
            
            # 结束日志
            end_log = f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] ========== Pipeline Complete (Total: {total_time:.1f}ms) =========="
            self.logs.append(end_log)
            self._emit("on_log", end_log)
            
            result = PipelineResult(
                mode=mode,
                isp_version=self.isp_version,
                total_time_ms=total_time,
                node_times=node_times,
                success=True,
                logs=self.logs.copy()
            )
            self._emit("on_pipeline_complete", result)
            return result
            
        except Exception as e:
            error_log = f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] !!! ERROR: {str(e)}"
            self.logs.append(error_log)
            self._emit("on_log", error_log)
            
            result = PipelineResult(
                mode=mode,
                isp_version=self.isp_version,
                total_time_ms=total_time,
                node_times=node_times,
                success=False,
                error_message=str(e),
                logs=self.logs.copy()
            )
            self._emit("on_error", str(e))
            return result
        finally:
            self.is_running = False
    
    def run_preview_async(self, callback: Optional[Callable] = None):
        """异步运行预览"""
        thread = threading.Thread(target=self.run_preview, args=(callback,))
        thread.daemon = True
        thread.start()
        return thread
    
    def run_capture_async(self, callback: Optional[Callable] = None):
        """异步运行拍照"""
        thread = threading.Thread(target=self.run_capture, args=(callback,))
        thread.daemon = True
        thread.start()
        return thread
    
    def stop(self):
        """停止运行"""
        self.is_running = False
    
    def get_preview_flow(self) -> List:
        """获取预览流程"""
        return PREVIEW_FLOW
    
    def get_capture_flow(self) -> List:
        """获取拍照流程"""
        return CAPTURE_FLOW
    
    def set_step_mode(self, enabled: bool):
        """设置单步模式"""
        self.step_mode = enabled
        if not enabled:
            self.step_event.set()

    def next_step(self):
        """执行下一步"""
        self.step_event.set()

    def get_node_by_layer(self, layer: str) -> List[Node]:
        """按层级获取节点"""
        return [n for n in self.nodes.values() if n.layer == layer]
    
    def get_statistics(self) -> Dict:
        """获取统计信息"""
        stats = {
            "isp_version": self.isp_version,
            "total_nodes": len(self.nodes),
            "nodes_by_layer": {},
            "performance": {}
        }
        
        # 按层统计
        for node in self.nodes.values():
            layer = node.layer
            if layer not in stats["nodes_by_layer"]:
                stats["nodes_by_layer"][layer] = 0
            stats["nodes_by_layer"][layer] += 1
            
            # 性能统计
            if node.metrics.process_count > 0:
                stats["performance"][node.id] = {
                    "avg_time_ms": node.metrics.avg_time_ms,
                    "process_count": node.metrics.process_count
                }
        
        return stats
