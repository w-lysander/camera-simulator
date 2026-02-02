"""
节点详情面板
"""
import tkinter as tk
from tkinter import ttk, scrolledtext
from typing import Optional

from data.node_data import DEBUG_METHODS, ISP_VERSIONS
from .styles import COLORS, FONTS


class NodeDetailPanel(ttk.Frame):
    """节点详情面板"""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.current_node = None
        self.current_isp = "ISP7"
        self._setup_ui()
    
    def _setup_ui(self):
        """设置UI"""
        # 创建Notebook用于标签页
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 基本信息标签页
        self.info_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.info_frame, text="📋 基本信息")
        self._setup_info_tab()
        
        # 代码路径标签页
        self.code_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.code_frame, text="📁 代码位置")
        self._setup_code_tab()
        
        # ISP差异标签页
        self.isp_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.isp_frame, text="🔧 ISP差异")
        self._setup_isp_tab()
        
        # 调试方法标签页
        self.debug_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.debug_frame, text="🐛 调试方法")
        self._setup_debug_tab()
    
    def _setup_info_tab(self):
        """设置基本信息标签页"""
        # 标题
        self.title_label = ttk.Label(
            self.info_frame, 
            text="选择节点查看详情",
            font=FONTS["subtitle"]
        )
        self.title_label.pack(pady=10)
        
        # 描述文本框
        self.desc_text = scrolledtext.ScrolledText(
            self.info_frame,
            wrap=tk.WORD,
            font=FONTS["body"],
            height=20,
            bg=COLORS["bg_medium"],
            fg=COLORS["text_primary"],
            insertbackground=COLORS["text_primary"],
            padx=10,
            pady=10
        )
        self.desc_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.desc_text.config(state=tk.DISABLED)
    
    def _setup_code_tab(self):
        """设置代码路径标签页"""
        self.code_label = ttk.Label(
            self.code_frame,
            text="代码路径",
            font=FONTS["subtitle"]
        )
        self.code_label.pack(pady=10)
        
        self.code_path_text = scrolledtext.ScrolledText(
            self.code_frame,
            wrap=tk.WORD,
            font=FONTS["code"],
            height=5,
            bg=COLORS["bg_medium"],
            fg="#4EC9B0",
            insertbackground=COLORS["text_primary"]
        )
        self.code_path_text.pack(fill=tk.X, padx=5, pady=5)
        self.code_path_text.config(state=tk.DISABLED)
        
        # 调试技巧
        ttk.Label(
            self.code_frame,
            text="调试技巧",
            font=FONTS["subtitle"]
        ).pack(pady=(20, 5))
        
        self.tips_text = scrolledtext.ScrolledText(
            self.code_frame,
            wrap=tk.WORD,
            font=FONTS["code_small"],
            height=15,
            bg=COLORS["bg_medium"],
            fg=COLORS["text_secondary"],
            insertbackground=COLORS["text_primary"]
        )
        self.tips_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.tips_text.config(state=tk.DISABLED)
    
    def _setup_isp_tab(self):
        """设置ISP差异标签页"""
        # ISP版本对比
        for isp in ["ISP6", "ISP7", "ISP7s"]:
            frame = ttk.LabelFrame(self.isp_frame, text=f"{isp} ({ISP_VERSIONS[isp]['name']})")
            frame.pack(fill=tk.X, padx=5, pady=5)
            
            # ISP信息
            info_text = tk.Text(
                frame,
                height=4,
                wrap=tk.WORD,
                font=FONTS["small"],
                bg=COLORS["bg_medium"],
                fg=COLORS["text_secondary"],
                relief=tk.FLAT
            )
            info_text.pack(fill=tk.X, padx=5, pady=5)
            info_text.config(state=tk.DISABLED)
            setattr(self, f"{isp.lower()}_text", info_text)
    
    def _setup_debug_tab(self):
        """设置调试方法标签页"""
        # 调试类别选择 - 第一行
        self.debug_category = tk.StringVar(value="memory")
        
        category_frame1 = ttk.Frame(self.debug_frame)
        category_frame1.pack(fill=tk.X, padx=5, pady=2)
        
        categories_row1 = [
            ("memory", "🧠 内存"),
            ("performance", "⚡ 性能"),
            ("stability", "🛡️ 稳定性"),
        ]
        
        for cat_id, cat_name in categories_row1:
            btn = ttk.Radiobutton(
                category_frame1,
                text=cat_name,
                value=cat_id,
                variable=self.debug_category,
                command=self._on_debug_category_change
            )
            btn.pack(side=tk.LEFT, padx=8)
        
        # 调试类别选择 - 第二行
        category_frame2 = ttk.Frame(self.debug_frame)
        category_frame2.pack(fill=tk.X, padx=5, pady=2)
        
        categories_row2 = [
            ("dump", "💾 Dump"),
            ("bringup", "🔌 功能导通"),
            ("trace", "📊 Trace分析"),
        ]
        
        for cat_id, cat_name in categories_row2:
            btn = ttk.Radiobutton(
                category_frame2,
                text=cat_name,
                value=cat_id,
                variable=self.debug_category,
                command=self._on_debug_category_change
            )
            btn.pack(side=tk.LEFT, padx=8)
        
        # 调试方法列表
        self.debug_list = tk.Listbox(
            self.debug_frame,
            font=FONTS["body"],
            height=6,
            bg=COLORS["bg_medium"],
            fg=COLORS["text_primary"],
            selectbackground=COLORS["accent"],
            relief=tk.FLAT
        )
        self.debug_list.pack(fill=tk.X, padx=5, pady=5)
        self.debug_list.bind("<<ListboxSelect>>", self._on_debug_method_select)
        
        # 调试详情
        self.debug_detail_text = scrolledtext.ScrolledText(
            self.debug_frame,
            wrap=tk.WORD,
            font=FONTS["code_small"],
            height=15,
            bg=COLORS["bg_medium"],
            fg="#CE9178",
            insertbackground=COLORS["text_primary"]
        )
        self.debug_detail_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.debug_detail_text.config(state=tk.DISABLED)
        
        # 初始化调试方法列表
        self._on_debug_category_change()
    
    def _on_debug_category_change(self):
        """调试类别变化"""
        category = self.debug_category.get()
        methods = DEBUG_METHODS.get(category, {}).get("methods", [])
        
        self.debug_list.delete(0, tk.END)
        for method in methods:
            self.debug_list.insert(tk.END, f"  {method['name']}")
    
    def _on_debug_method_select(self, event):
        """选择调试方法"""
        selection = self.debug_list.curselection()
        if not selection:
            return
        
        idx = selection[0]
        category = self.debug_category.get()
        methods = DEBUG_METHODS.get(category, {}).get("methods", [])
        
        if idx < len(methods):
            method = methods[idx]
            self._show_debug_method(method)
    
    def _show_debug_method(self, method: dict):
        """显示调试方法详情"""
        self.debug_detail_text.config(state=tk.NORMAL)
        self.debug_detail_text.delete(1.0, tk.END)
        
        content = f"""
【{method['name']}】

命令: {method['command']}

说明: {method['description']}

示例:
{method['example']}
"""
        self.debug_detail_text.insert(tk.END, content)
        self.debug_detail_text.config(state=tk.DISABLED)
    
    def set_isp_version(self, isp: str):
        """设置当前ISP版本"""
        self.current_isp = isp
        if self.current_node:
            self.show_node(self.current_node)
    
    def show_node(self, node):
        """显示节点详情"""
        self.current_node = node
        
        # 更新基本信息
        self.title_label.config(text=f"{node.chinese_name} ({node.name})")
        
        self.desc_text.config(state=tk.NORMAL)
        self.desc_text.delete(1.0, tk.END)
        self.desc_text.insert(tk.END, node.description)
        self.desc_text.config(state=tk.DISABLED)
        
        # 更新代码路径
        self.code_path_text.config(state=tk.NORMAL)
        self.code_path_text.delete(1.0, tk.END)
        self.code_path_text.insert(tk.END, node.code_path or "N/A")
        self.code_path_text.config(state=tk.DISABLED)
        
        # 更新调试技巧
        self.tips_text.config(state=tk.NORMAL)
        self.tips_text.delete(1.0, tk.END)
        for i, tip in enumerate(node.debug_tips, 1):
            self.tips_text.insert(tk.END, f"{i}. {tip}\n\n")
        self.tips_text.config(state=tk.DISABLED)
        
        # 更新ISP差异
        for isp in ["ISP6", "ISP7", "ISP7s"]:
            text_widget = getattr(self, f"{isp.lower()}_text", None)
            if text_widget:
                text_widget.config(state=tk.NORMAL)
                text_widget.delete(1.0, tk.END)
                diff_text = node.isp_diff.get(isp, "无特殊差异")
                text_widget.insert(tk.END, diff_text)
                text_widget.config(state=tk.DISABLED)
    
    def clear(self):
        """清空详情"""
        self.current_node = None
        self.title_label.config(text="选择节点查看详情")
        
        for widget in [self.desc_text, self.code_path_text, self.tips_text]:
            widget.config(state=tk.NORMAL)
            widget.delete(1.0, tk.END)
            widget.config(state=tk.DISABLED)
