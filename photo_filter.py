import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk

class PhotoSelectTool:
    def __init__(self, window):
        self.win = window
        # 设置默认全屏
        self.win.attributes("-fullscreen", True)
        self.win.title("摄影照片快速初筛工具 JPG+RAW配对复制")

        # 路径存储
        self.src_folder = ""
        self.dst_folder = ""
        # 照片配对列表：[(jpg完整路径, raw完整路径 or None), ...]
        self.photo_pairs = []
        self.cur_index = 0
        self.tk_img = None
        # 当前图片旋转角度
        self.rotate_angle = 0

        self.create_widget()
        self.bind_keyboard()
        # 启动选择目录
        self.choose_folder()

    def create_widget(self):
        # 顶部控制区域
        top_frame = tk.Frame(self.win)
        top_frame.pack(fill=tk.X, padx=12, pady=6)

        tk.Button(
            top_frame, text="重新选择文件夹",
            command=self.choose_folder, width=12
        ).pack(side=tk.LEFT)

        self.info_label = tk.Label(top_frame, text="等待加载照片", font=("微软雅黑", 10))
        self.info_label.pack(side=tk.LEFT, padx=25)

        # 图片预览画布
        img_frame = tk.Frame(self.win)
        img_frame.pack(expand=True, fill=tk.BOTH, padx=12, pady=6)
        self.canvas = tk.Canvas(img_frame, bg="#1a1a1a")
        self.canvas.pack(expand=True, fill=tk.BOTH)

        # 底部操作提示
        tip_text = (
            "快捷键：← 上一张｜→ 下一张｜Enter 复制当前JPG+RAW｜ESC退出全屏并关闭程序 "
            "｜R 顺时针旋转90°｜L 逆时针旋转90°"
        )
        tip_label = tk.Label(
            self.win,
            text=tip_text,
            bg="#303030", fg="#eeeeee", height=2, font=("微软雅黑", 10)
        )
        tip_label.pack(fill=tk.X)

    def bind_keyboard(self):
        # 基础浏览快捷键
        self.win.bind("<Left>", lambda e: self.prev_photo())
        self.win.bind("<Right>", lambda e: self.next_photo())
        self.win.bind("<Return>", lambda e: self.copy_current_files())
        self.win.bind("<Escape>", lambda e: self.exit_fullscreen_close())
        # 旋转快捷键
        self.win.bind("r", lambda e: self.rotate_image(90))
        self.win.bind("R", lambda e: self.rotate_image(90))
        self.win.bind("l", lambda e: self.rotate_image(-90))
        self.win.bind("L", lambda e: self.rotate_image(-90))

    def exit_fullscreen_close(self):
        """ESC退出全屏并关闭窗口"""
        self.win.attributes("-fullscreen", False)
        self.win.destroy()

    def rotate_image(self, delta):
        """旋转预览图片，只改变界面显示，不修改源文件"""
        if not self.photo_pairs:
            return
        self.rotate_angle = (self.rotate_angle + delta) % 360
        self.show_preview()

    def choose_folder(self):
        # 选择源目录
        self.src_folder = filedialog.askdirectory(title="第一步：选择存放JPG+RAW原始照片文件夹")
        if not self.src_folder:
            messagebox.showwarning("终止", "未选择源文件夹，程序退出")
            self.win.destroy()
            return

        # 选择输出目录
        self.dst_folder = filedialog.askdirectory(title="第二步：选择筛选后照片保存文件夹")
        if not self.dst_folder:
            messagebox.showwarning("终止", "未选择目标文件夹，程序退出")
            self.win.destroy()
            return

        self.scan_match_photos()
        if len(self.photo_pairs) == 0:
            messagebox.showerror("扫描结果", "目录内未识别到JPG照片，检查文件夹内容")
        else:
            self.cur_index = 0
            self.rotate_angle = 0
            self.show_preview()

    def scan_match_photos(self):
        """扫描文件夹，自动配对同名JPG与RAW，去重不重复展示"""
        # 支持的RAW后缀
        raw_suffix_list = {".cr2", ".cr3", ".arw", ".nef", ".orf", ".rw2", ".dng", ".raf", ".pef"}
        jpg_dict = {}

        # 第一步：收集所有jpg文件
        for file_name in os.listdir(self.src_folder):
            full_path = os.path.join(self.src_folder, file_name)
            if not os.path.isfile(full_path):
                continue
            name_stem, ext = os.path.splitext(file_name)
            ext_low = ext.lower()
            if ext_low in (".jpg", ".jpeg"):
                jpg_dict[name_stem] = full_path

        # 第二步：匹配同名RAW文件
        self.photo_pairs.clear()
        binded_stem = set()

        # 遍历RAW文件绑定对应JPG
        for file_name in os.listdir(self.src_folder):
            full_path = os.path.join(self.src_folder, file_name)
            if not os.path.isfile(full_path):
                continue
            name_stem, ext = os.path.splitext(file_name)
            ext_low = ext.lower()
            if ext_low in raw_suffix_list and name_stem in jpg_dict and name_stem not in binded_stem:
                self.photo_pairs.append((jpg_dict[name_stem], full_path))
                binded_stem.add(name_stem)

        # 单独只有JPG、没有RAW的照片加入列表
        for stem, jpg_path in jpg_dict.items():
            if stem not in binded_stem:
                self.photo_pairs.append((jpg_path, None))

    def show_preview(self):
        """加载当前JPG图片预览，叠加旋转角度"""
        if not self.photo_pairs:
            self.canvas.delete(tk.ALL)
            self.info_label.config(text="无照片")
            return

        jpg_path, _ = self.photo_pairs[self.cur_index]
        total_num = len(self.photo_pairs)
        self.info_label.config(
            text=f"进度：{self.cur_index+1}/{total_num} | 当前文件：{os.path.basename(jpg_path)} | 预览旋转：{self.rotate_angle}°"
        )

        try:
            # 获取画布实际尺寸
            self.win.update()
            c_width = self.canvas.winfo_width()
            c_height = self.canvas.winfo_height()
            if c_width < 20:
                c_width, c_height = 1200, 700

            # 打开图片
            img = Image.open(jpg_path)
            # 执行旋转（expand=True自动适配画布尺寸）
            img = img.rotate(self.rotate_angle, expand=True)
            # 等比例缩放适配画布
            img.thumbnail((c_width - 40, c_height - 40))
            self.tk_img = ImageTk.PhotoImage(img)

            self.canvas.delete(tk.ALL)
            self.canvas.create_image(c_width//2, c_height//2, image=self.tk_img)
        except Exception as err:
            self.canvas.delete(tk.ALL)
            self.canvas.create_text(
                c_width//2, c_height//2,
                text=f"图片加载失败\n{str(err)}",
                fill="#ff6666", font=("微软雅黑", 11)
            )

    def prev_photo(self):
        if self.cur_index > 0:
            self.cur_index -= 1
            self.rotate_angle = 0  # 切图重置旋转角度
            self.show_preview()

    def next_photo(self):
        if self.cur_index < len(self.photo_pairs) - 1:
            self.cur_index += 1
            self.rotate_angle = 0  # 切图重置旋转角度
            self.show_preview()

    def copy_current_files(self):
        """复制当前JPG以及对应的RAW文件到目标文件夹，源文件完全保留"""
        if not self.photo_pairs:
            return

        jpg_file, raw_file = self.photo_pairs[self.cur_index]
        copy_success = []

        # 复制JPG文件
        try:
            shutil.copy2(jpg_file, self.dst_folder)
            copy_success.append(os.path.basename(jpg_file))
        except Exception as e:
            messagebox.showerror("JPG复制失败", f"{os.path.basename(jpg_file)}\n错误：{str(e)}")

        # 存在RAW文件则一并复制
        if raw_file is not None:
            try:
                shutil.copy2(raw_file, self.dst_folder)
                copy_success.append(os.path.basename(raw_file))
            except Exception as e:
                messagebox.showerror("RAW复制失败", f"{os.path.basename(raw_file)}\n错误：{str(e)}")

        if copy_success:
            messagebox.showinfo("复制完成", f"已选中复制：\n{chr(10).join(copy_success)}")
            # 复制完毕自动跳到下一张
            self.next_photo()

if __name__ == "__main__":
    main_window = tk.Tk()
    app = PhotoSelectTool(main_window)
    main_window.mainloop()
