"""
MTK Camera Pipeline 节点数据 definition
包含所有节点的功能描述、调试方法等信息
"""

# ISP 版本定义
ISP_VERSIONS = {
    "ISP6": {
        "name": "ISP 6.0",
        "chips": ["MT6893 (Dimensity 1200)", "MT6891 (Dimensity 1100)"],
        "features": ["双P1支持", "4K@60fps", "AI降噪基础版", "14-bit HDR"],
        "max_resolution": "108MP",
        "video_capability": "4K@60fps / 1080p@240fps",
    },
    "ISP7": {
        "name": "ISP 7.0", 
        "chips": ["MT6895 (Dimensity 8100)", "MT6896 (Dimensity 8200)"],
        "features": ["三P1支持", "4K@120fps", "AI降噪增强", "18-bit HDR", "RGBW支持"],
        "max_resolution": "200MP",
        "video_capability": "4K@120fps / 8K@24fps",
    },
    "ISP7s": {
        "name": "ISP 7s",
        "chips": ["MT6985 (Dimensity 9200)", "MT6989 (Dimensity 9300)"],
        "features": ["三P1增强", "8K@30fps", "AI-ISP融合", "18-bit HDR Pro", "语义感知"],
        "max_resolution": "320MP",
        "video_capability": "8K@30fps HDR / 4K@120fps HDR",
    }
}

# 调试方法定义
DEBUG_METHODS = {
    "memory": {
        "title": "内存调试方法",
        "icon": "🧠",
        "methods": [
            {
                "name": "dumpsys meminfo 详解",
                "command": "adb shell dumpsys meminfo <pid>",
                "description": "查看进程内存使用情况，包括Native Heap、Dalvik Heap等",
                "example": "adb shell dumpsys meminfo com.mediatek.camera"
            },
            {
                "name": "ION/DMA-BUF Buffer追踪",
                "command": "adb shell cat /sys/kernel/debug/ion/",
                "description": "追踪Camera Buffer的ION内存分配",
                "example": "adb shell cat /sys/kernel/debug/ion/ion_mm_heap"
            }
        ]
    },
    "performance": {
        "title": "性能调试方法",
        "icon": "⚡",
        "methods": [
            {
                "name": "Systrace 全面分析",
                "command": "python systrace.py",
                "description": "抓取Camera Pipeline的系统级trace，分析各节点耗时",
                "example": "python systrace.py -o trace.html -t 5 camera hal freq"
            }
        ]
    },
    "stability": {
        "title": "稳定性调试方法",
        "icon": "🛡️",
        "methods": [
            {
                "name": "AEE DB 分析",
                "command": "aee_extract",
                "description": "分析系统Crash、ANR产生的AEE数据库",
                "example": "aee_extract db.01.fatal.00.camerahalserver"
            }
        ]
    },
    "dump": {
        "title": "Dump调试方法",
        "icon": "💾",
        "methods": [
            {
                "name": "HAL层 Buffer Dump",
                "command": "setprop vendor.debug.camera.dump 1",
                "description": "Dump HAL层中间节点的Buffer数据(RAW/YUV)",
                "example": "adb shell setprop vendor.debug.camera.dump 1"
            }
        ]
    },
    "bringup": {
        "title": "功能导通方法",
        "icon": "🔌",
        "methods": [
            {
                "name": "Sensor 导通检查",
                "command": "kd_camera_hw",
                "description": "检查从上电到出图的完整过程",
                "example": "adb logcat | grep kd_camera_hw"
            }
        ]
    },
    "trace": {
        "title": "Trace 分析方法",
        "icon": "📊",
        "methods": [
            {
                "name": "Perfetto 高级追踪",
                "command": "adb shell perfetto",
                "description": "分析CPU/GPU/内存和线程调度",
                "example": "adb shell perfetto -c config.pbtx"
            }
        ]
    }
}

# 节点数据详情 - 按照 Android Camera 架构严格定义
NODE_DATA = {
    "app_layer": {
        "layer": "APP",
        "color": "#4CAF50",
        "nodes": {
            "camera_app": {
                "name": "Camera App",
                "chinese_name": "相机应用",
                "description": "Android 相机应用。通过 Camera2 API 发送 CaptureRequest 控制流。它是整个 Pipeline 的起点。",
                "code_path": "vendor/mediatek/proprietary/packages/apps/Camera2",
                "debug_tips": ["查看 dumpsys window displays", "检查 App Log: MtkCam/App"],
                "isp_diff": {"ISP7": "支持多窗口预览优化", "ISP7s": "集成智能场景识别"}
            },
            "camera2_api": {
                "name": "Camera2 API",
                "chinese_name": "Camera2 API层",
                "description": "Android 标准 Camera API。封装请求并由框架分发。它是 App 与系统服务的沟通桥梁。",
                "code_path": "frameworks/base/core/java/android/hardware/camera2",
                "debug_tips": ["开启 API Trace: setprop camera.debug.trace 1"],
                "isp_diff": {"ISP6": "标准Camera2 API", "ISP7": "新增18-bit RAW支持", "ISP7s": "新增语义分割元数据"}
            }
        }
    },
    "framework_layer": {
        "layer": "FWK",
        "color": "#2196F3",
        "nodes": {
            "camera_service": {
                "name": "CameraService",
                "chinese_name": "系统服务",
                "description": "CameraService (libcameraservice)。系统核心服务，运行在 cameraserver 进程中，处理 HIDL/AIDL 请求转发。",
                "code_path": "frameworks/av/services/camera/libcameraservice",
                "debug_tips": ["adb shell dumpsys media.camera", "adb logcat -s CameraService Camera3Device"],
                "isp_diff": {"ISP6": "HIDL 2.4/2.5接口", "ISP7": "支持AIDL接口", "ISP7s": "AIDL + 扩展Vendor接口"}
            },
            "camera_provider_manager": {
                "name": "CameraProviderManager",
                "chinese_name": "Provider管理器",
                "description": "管理系统中所有的 Camera Provider 服务。它是系统服务连接驱动 HAL 的组件。",
                "code_path": "frameworks/av/services/camera/libcameraservice/common/",
                "debug_tips": ["adb shell lshal | grep camera", "adb logcat -s CameraProviderManager"],
                "isp_diff": {"ISP6": "HIDL 2.4-2.6", "ISP7": "HIDL 2.7 + AIDL过渡", "ISP7s": "纯AIDL接口"}
            }
        }
    },
    "hal_layer": {
        "layer": "HAL",
        "color": "#FF9800",
        "nodes": {
            "camera_provider": {
                "name": "Camera Provider",
                "chinese_name": "相机Provider",
                "description": "MTK HAL 实现的核心入口 (Hardware Interface Layer)。实现厂商特有的相机控制逻辑。",
                "code_path": "vendor/mediatek/proprietary/hardware/mtkcam3/main/hal/",
                "debug_tips": ["adb logcat -s MtkCam/CamProvider", "vendor.debug.camera.provider.log 开启详细日志"],
                "isp_diff": {"ISP6": "mtkcam3标准架构", "ISP7": "新增StreamConfig优化", "ISP7s": "AI Pipeline集成"}
            },
            "pipeline_model": {
                "name": "Pipeline Model",
                "chinese_name": "管线模型",
                "description": "MTK 独有的管线模型调度层。负责将 CaptureRequest 拆解并分发给各功能节点。",
                "code_path": "vendor/mediatek/proprietary/hardware/mtkcam3/pipeline/model/",
                "debug_tips": ["adb logcat -s MtkCam/PipelineModel", "vendor.debug.camera.pipeline.dump 1"],
                "isp_diff": {"ISP6": "双P1管线", "ISP7": "三P1管线 + Feature增强", "ISP7s": "AI融合管线"}
            },
            "3a_hal": {
                "name": "3A HAL",
                "chinese_name": "3A算法层",
                "description": "处理 AE/AF/AWB 算法。与传感器驱动交互调整硬件曝光参数。",
                "code_path": "vendor/mediatek/proprietary/hardware/mtkcam3/3a/",
                "debug_tips": ["adb logcat -s MtkCam/3A MtkCam/ae_mgr", "vendor.debug.camera.dump.aao 1"],
                "isp_diff": {"ISP6": "传统3A算法", "ISP7": "AI辅助3A", "ISP7s": "深度学习3A"}
            },
            "p1_node": {
                "name": "P1Node",
                "chinese_name": "P1节点",
                "description": "Pass 1 处理节点。实时从传感器接收 RAW 数据，并进行初步 ISP 处理。",
                "code_path": "vendor/mediatek/proprietary/hardware/mtkcam3/pipeline/hwnode/p1/",
                "debug_tips": ["adb logcat -s MtkCam/P1Node", "vendor.debug.camera.dump.raw 1"],
                "isp_diff": {"ISP6": "双P1, 最大108MP", "ISP7": "三P1, 支持RGBW", "ISP7s": "三P1增强, AI预处理"}
            },
            "p2_streaming_node": {
                "name": "P2StreamingNode",
                "chinese_name": "P2流节点",
                "description": "Pass 2 预览/录像处理节点。负责 YUV 域的后处理、降噪和显示输出。",
                "code_path": "vendor/mediatek/proprietary/hardware/mtkcam3/pipeline/hwnode/p2/",
                "debug_tips": ["adb logcat -s MtkCam/P2StreamingNode", "vendor.debug.camera.dump.p2.streaming 1"],
                "isp_diff": {"ISP6": "基础NR3D", "ISP7": "增强NR3D + AI辅助", "ISP7s": "AI-NR3D融合"}
            },
            "p2_capture_node": {
                "name": "P2CaptureNode",
                "chinese_name": "P2拍照节点",
                "description": "Pass 2 拍照处理节点。负责全分辨率高质量 YUV 处理和画质优化。",
                "code_path": "vendor/mediatek/proprietary/hardware/mtkcam3/pipeline/hwnode/p2/",
                "debug_tips": ["adb logcat -s MtkCam/P2CaptureNode", "vendor.debug.camera.dump.p2.capture 1"],
                "isp_diff": {"ISP6": "MFNR 4帧", "ISP7": "MFNR 8帧 + AINR基础", "ISP7s": "AINR增强 + 语义感知"}
            },
            "feature_pipe": {
                "name": "Feature Pipe",
                "chinese_name": "特性管线",
                "description": "附加特性处理。如 HDR, MFNR, Bokeh 等多帧算法的执行管线。",
                "code_path": "vendor/mediatek/proprietary/hardware/mtkcam3/feature/core/featurePipe/",
                "debug_tips": ["adb logcat -s MtkCam/FeaturePipe", "vendor.debug.camera.feature.dump 1"],
                "isp_diff": {"ISP6": "基础Feature集", "ISP7": "AINR + 增强HDR", "ISP7s": "AI Feature全家桶"}
            },
            "jpeg_node": {
                "name": "JpegNode",
                "chinese_name": "JPEG节点",
                "description": "JPEG 硬件编码节点。将处理后的 YUV 图片压缩为 JPEG 格式。",
                "code_path": "vendor/mediatek/proprietary/hardware/mtkcam3/pipeline/hwnode/jpeg/",
                "debug_tips": ["adb logcat -s MtkCam/JpegNode", "检查JPEG编码时间"],
                "isp_diff": {"ISP6": "标准JPEG编码", "ISP7": "增强Exif", "ISP7s": "AI增强Exif + HDR元数据"}
            },
            "fd_node": {
                "name": "FDNode",
                "chinese_name": "人脸检测节点",
                "description": "负责人脸检测和分析的独立硬件节点。",
                "code_path": "vendor/mediatek/proprietary/hardware/mtkcam3/pipeline/hwnode/fd/",
                "debug_tips": ["adb logcat -s MtkCam/FDNode", "vendor.debug.camera.fd.dump 1"],
                "isp_diff": {"ISP6": "传统FD", "ISP7": "AI-FD", "ISP7s": "AI-FD Pro"}
            }
        }
    },
    "driver_layer": {
        "layer": "DRV",
        "color": "#9C27B0",
        "nodes": {
            "isp_driver": {
                "name": "ISP Driver",
                "chinese_name": "ISP驱动",
                "description": "Linux Kernel ISP 驱动。控制 ISP 硬件寄存器、配置 DMA 通道和中断处理。",
                "code_path": "kernel-x.x/drivers/media/platform/mtk-isp/",
                "debug_tips": ["dmesg | grep -i isp", "adb shell cat /proc/driver/isp_reg"],
                "isp_diff": {"ISP6": "ISP6.0驱动", "ISP7": "ISP7.0驱动", "ISP7s": "ISP7s驱动"}
            },
            "sensor_driver": {
                "name": "Sensor Driver",
                "chinese_name": "Sensor驱动",
                "description": "控制 CMOS 传感器硬件。负责配置曝光、增益及其它硬件链路参数。",
                "code_path": "kernel-x.x/drivers/media/platform/mtk-isp/imgsensor/",
                "debug_tips": ["adb logcat -s kd_camera_hw", "cat /proc/driver/imgsensor"],
                "isp_diff": {"ISP6": "支持108MP", "ISP7": "支持200MP + RGBW", "ISP7s": "支持320MP"}
            }
        }
    },
    "hardware_layer": {
        "layer": "HW",
        "color": "#F44336",
        "nodes": {
            "image_sensor": {
                "name": "Image Sensor",
                "chinese_name": "传感器硬件",
                "description": "CMOS 硬件设备。将光捕获并输出 MIPI 数据流。是整个 Pipeline 的物理起点。",
                "code_path": "N/A (Hardware)",
                "debug_tips": ["分析RAW图像质量", "测量SNR"],
                "isp_diff": {"ISP6": "最大支持108MP", "ISP7": "最大支持200MP", "ISP7s": "最大支持320MP"}
            },
            "isp_hardware": {
                "name": "ISP Hardware",
                "chinese_name": "ISP硬件",
                "description": "MTK 自研 ISP 硬件引擎。包含 P1 处理单元、P2 处理单元和高速总线链路。",
                "code_path": "N/A (Silicon)",
                "debug_tips": ["监控ISP功耗", "检查ISP寄存器状态"],
                "isp_diff": {"ISP6": "双P1 + 单P2", "ISP7": "三P1 + 增强P2", "ISP7s": "三P1增强 + AI单元"}
            }
        }
    }
}

# 预览流程 - 完整模式
PREVIEW_FLOW = [
    ("camera_app", "App 发起预览请求"),
    ("camera2_api", "API 封装并转发请求"),
    ("camera_service", "系统服务分发请求"),
    ("camera_provider_manager", "Provider管理器寻找匹配HAL"),
    ("camera_provider", "HAL Provider 接收请求"),
    ("pipeline_model", "Pipeline Model 构建预览管线"),
    ("3a_hal", "3A 算法计算实时参数"),
    ("sensor_driver", "硬件驱动设置曝光参数"),
    ("image_sensor", "Sensor 物理曝光 & 输出 RAW"),
    ("isp_driver", "ISP 接收 MIPI 并调度硬件"),
    ("isp_hardware", "ISP 执行 Pass 1 处理"),
    ("p1_node", "P1 节点输出实时预览 RAW"),
    ("p2_streaming_node", "P2 节点执行 YUV 处理 & 降噪"),
    ("fd_node", "人脸检测处理"),
    ("camera_app", "主画面显示预览图像")
]

# 拍照流程 - 完整模式
CAPTURE_FLOW = [
    ("camera_app", "用户按下快门"),
    ("camera2_api", "API 发送 CaptureRequest"),
    ("camera_service", "进入拍照控制序列"),
    ("camera_provider", "HAL 准备拍照资源"),
    ("pipeline_model", "构建拍照 Pipeline"),
    ("3a_hal", "锁定 AE/AF 并确认曝光"),
    ("sensor_driver", "触发高分辨率曝光"),
    ("image_sensor", "Sensor 输出全尺寸 RAW"),
    ("isp_hardware", "ISP 硬件全速执行"),
    ("p1_node", "P1 节点生成全尺寸 RAW"),
    ("p2_capture_node", "P2 节点高质量 YUV 处理"),
    ("feature_pipe", "MFNR/HDR/AI 增强处理"),
    ("jpeg_node", "硬件 JPEG 编码"),
    ("camera_app", "UI 层显示结果并保存")
]
