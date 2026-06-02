# MIT License
#
# Copyright (c) 2026 Charles Xiao
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.



import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import re
import pyperclip
from pynput.keyboard import Controller as KeyboardController

class TypingTool:
    def __init__(self, root):
        self.root = root
        self.root.title("剪贴板模拟输入工具")
        self.running = False
        self.keyboard = KeyboardController()

        # 界面变量
        self.mode_var = tk.StringVar(value="文本段模式")
        self.tab_count_var = tk.IntVar(value=1)
        self.interval_ms_var = tk.IntVar(value=50)
        self.delay_sec_var = tk.DoubleVar(value=2.0)

        self.create_widgets()

    def create_widgets(self):
        # 模式选择
        mode_frame = ttk.LabelFrame(self.root, text="模式", padding=5)
        mode_frame.pack(fill=tk.X, padx=5, pady=5)
        mode_combo = ttk.Combobox(mode_frame, textvariable=self.mode_var,
                                  values=["文本段模式", "表格模式"], state="readonly")
        mode_combo.pack(fill=tk.X)
        mode_combo.bind("<<ComboboxSelected>>", self.on_mode_change)

        # Tab数量（仅表格模式有效）
        tab_frame = ttk.Frame(self.root)
        tab_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Label(tab_frame, text="Tab数量（表格模式）:").pack(side=tk.LEFT)
        self.tab_spinbox = ttk.Spinbox(tab_frame, from_=1, to=20, textvariable=self.tab_count_var, width=5)
        self.tab_spinbox.pack(side=tk.LEFT, padx=5)

        # 字符间隔
        interval_frame = ttk.Frame(self.root)
        interval_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Label(interval_frame, text="字符间隔（毫秒）:").pack(side=tk.LEFT)
        interval_spinbox = ttk.Spinbox(interval_frame, from_=0, to=1000, textvariable=self.interval_ms_var, width=6)
        interval_spinbox.pack(side=tk.LEFT, padx=5)

        # 开始前延迟
        delay_frame = ttk.Frame(self.root)
        delay_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Label(delay_frame, text="开始前延迟（秒）:").pack(side=tk.LEFT)
        delay_spinbox = ttk.Spinbox(delay_frame, from_=0.0, to=30.0, increment=0.5,
                                    textvariable=self.delay_sec_var, width=6)
        delay_spinbox.pack(side=tk.LEFT, padx=5)

        # 剪贴板预览
        preview_frame = ttk.LabelFrame(self.root, text="剪贴板内容预览", padding=5)
        preview_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.preview_text = tk.Text(preview_frame, height=6, wrap=tk.WORD)
        self.preview_text.pack(fill=tk.BOTH, expand=True)
        refresh_btn = ttk.Button(preview_frame, text="刷新预览", command=self.refresh_preview)
        refresh_btn.pack(pady=2)

        # 状态栏与按钮
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_label.pack(fill=tk.X, padx=5, pady=2)

        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        self.start_btn = ttk.Button(btn_frame, text="开始输入", command=self.start_typing)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        self.stop_btn = ttk.Button(btn_frame, text="停止", command=self.stop_typing, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        # 初始状态
        self.refresh_preview()
        self.on_mode_change()

    def on_mode_change(self, event=None):
        """根据模式启用/禁用 Tab 数量输入框"""
        if self.mode_var.get() == "表格模式":
            self.tab_spinbox.config(state="normal")
        else:
            self.tab_spinbox.config(state="disabled")

    def refresh_preview(self):
        """读取剪贴板并更新预览区域"""
        try:
            text = pyperclip.paste()
            self.preview_text.delete(1.0, tk.END)
            self.preview_text.insert(tk.END, text)
        except Exception as e:
            self.preview_text.delete(1.0, tk.END)
            self.preview_text.insert(tk.END, f"读取剪贴板失败：{e}")

    def start_typing(self):
        if self.running:
            messagebox.showwarning("提示", "已经在输入中，请等待或停止")
            return

        # 获取参数
        mode = self.mode_var.get()
        try:
            tab_count = self.tab_count_var.get()
            interval_ms = self.interval_ms_var.get()
            delay_sec = self.delay_sec_var.get()
        except Exception as e:
            messagebox.showerror("错误", f"参数无效：{e}")
            return

        # 获取剪贴板内容
        try:
            raw_text = pyperclip.paste()
            if not raw_text:
                messagebox.showwarning("警告", "剪贴板内容为空")
                return
        except Exception as e:
            messagebox.showerror("错误", f"无法读取剪贴板：{e}")
            return

        # 根据模式处理文本
        if mode == "表格模式":
            # 统一换行符，并将每个换行替换为指定数量的 Tab
            normalized = raw_text.replace('\r\n', '\n').replace('\r', '\n')
            tab_str = '\t' * tab_count
            processed = normalized.replace('\n', tab_str)
        else:  # 文本段模式
            processed = raw_text

        # 启动后台线程
        self.running = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_var.set(f"准备输入，延迟 {delay_sec} 秒...")
        thread = threading.Thread(target=self._typing_thread,
                                  args=(processed, interval_ms, delay_sec),
                                  daemon=True)
        thread.start()

    def _typing_thread(self, text, interval_ms, delay_sec):
        # 可中断的延迟
        start_time = time.time()
        while time.time() - start_time < delay_sec and self.running:
            time.sleep(0.1)
        if not self.running:
            self.root.after(0, self._finish_typing)
            return

        self.root.after(0, lambda: self.status_var.set("正在输入..."))
        interval_sec = interval_ms / 1000.0
        total_len = len(text)

        for idx, ch in enumerate(text):
            if not self.running:
                break
            try:
                # 发送单个字符（支持中文、Tab、回车等）
                self.keyboard.type(ch)
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("输入错误", f"模拟输入失败：{e}"))
                break
            time.sleep(interval_sec)
            if idx % 50 == 0:  # 更新进度（降低刷新频率）
                self.root.after(0, lambda i=idx, t=total_len: self.status_var.set(f"正在输入... {i}/{t}"))

        self.root.after(0, self._finish_typing)

    def _finish_typing(self):
        self.running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_var.set("输入完成")

    def stop_typing(self):
        if self.running:
            self.running = False
            self.status_var.set("正在停止...")
        else:
            messagebox.showinfo("提示", "没有正在进行的输入")

if __name__ == "__main__":
    root = tk.Tk()
    app = TypingTool(root)
    root.mainloop()