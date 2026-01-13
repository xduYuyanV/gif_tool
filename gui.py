import sys
import os
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QListWidget, QPushButton, QLabel, QFileDialog, 
                             QSpinBox, QDoubleSpinBox, QCheckBox, QGroupBox, 
                             QMessageBox, QSplitter, QAbstractItemView, QListWidgetItem,
                             QStyleFactory, QApplication, QTabWidget, QLineEdit)
from PyQt5.QtCore import Qt, QSize, QMimeData, QUrl, pyqtSignal, QThread
from PyQt5.QtGui import QPixmap, QIcon, QDrag, QMovie
from PIL import Image
from gif_generator import GifGenerator

class DraggableListWidget(QListWidget):
    imagesDropped = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDrop)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.accept()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            links = []
            for url in event.mimeData().urls():
                links.append(str(url.toLocalFile()))
            self.imagesDropped.emit(links)
        else:
            super().dropEvent(event)

class GifCreatorWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.layout = QHBoxLayout(self)
        
        # Splitter for resizable panels
        self.splitter = QSplitter(Qt.Horizontal)
        self.layout.addWidget(self.splitter)
        
        # Left Panel - Image List
        self.left_panel = QWidget()
        self.left_layout = QVBoxLayout(self.left_panel)
        self.left_layout.setContentsMargins(0, 0, 0, 0)
        
        self.list_label = QLabel("图片列表 (拖拽可排序 / 拖入文件)")
        self.left_layout.addWidget(self.list_label)
        
        self.image_list = DraggableListWidget(self)
        self.image_list.itemClicked.connect(self.display_selected_image)
        self.image_list.imagesDropped.connect(self.add_images)
        self.left_layout.addWidget(self.image_list)
        
        self.btn_layout = QHBoxLayout()
        self.add_btn = QPushButton("添加图片")
        self.add_btn.clicked.connect(self.browse_images)
        self.remove_btn = QPushButton("移除选中")
        self.remove_btn.clicked.connect(self.remove_selected_images)
        self.clear_btn = QPushButton("清空所有")
        self.clear_btn.clicked.connect(self.clear_all_images)
        
        self.btn_layout.addWidget(self.add_btn)
        self.btn_layout.addWidget(self.remove_btn)
        self.btn_layout.addWidget(self.clear_btn)
        self.left_layout.addLayout(self.btn_layout)
        
        self.splitter.addWidget(self.left_panel)
        
        # Right Panel - Preview & Settings
        self.right_panel = QWidget()
        self.right_layout = QVBoxLayout(self.right_panel)
        self.right_layout.setContentsMargins(10, 0, 0, 0)
        
        # Preview Area
        self.preview_group = QGroupBox("预览")
        self.preview_layout = QVBoxLayout(self.preview_group)
        self.preview_label = QLabel("未选择图片")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumSize(300, 300)
        self.preview_label.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ccc;")
        self.preview_layout.addWidget(self.preview_label)
        self.right_layout.addWidget(self.preview_group)
        
        # Settings Area
        self.settings_group = QGroupBox("GIF 设置")
        self.settings_layout = QVBoxLayout(self.settings_group)
        
        # Duration
        self.duration_layout = QHBoxLayout()
        self.duration_label = QLabel("单帧时长 (秒):")
        self.duration_spin = QDoubleSpinBox()
        self.duration_spin.setRange(0.01, 10.0)
        self.duration_spin.setSingleStep(0.05)
        self.duration_spin.setValue(0.5)
        self.duration_layout.addWidget(self.duration_label)
        self.duration_layout.addWidget(self.duration_spin)
        self.settings_layout.addLayout(self.duration_layout)
        
        # Loop
        self.loop_layout = QHBoxLayout()
        self.loop_check = QCheckBox("无限循环")
        self.loop_check.setChecked(True)
        self.loop_check.toggled.connect(self.toggle_loop_spin)
        self.loop_spin = QSpinBox()
        self.loop_spin.setRange(1, 100)
        self.loop_spin.setEnabled(False)
        self.loop_spin.setSuffix(" 次循环")
        self.loop_layout.addWidget(self.loop_check)
        self.loop_layout.addWidget(self.loop_spin)
        self.settings_layout.addLayout(self.loop_layout)
        
        # Resize
        self.resize_layout = QHBoxLayout()
        self.resize_check = QCheckBox("调整大小")
        self.resize_check.toggled.connect(self.toggle_resize_spin)
        self.width_spin = QSpinBox()
        self.width_spin.setRange(1, 5000)
        self.width_spin.setValue(500)
        self.width_spin.setPrefix("宽: ")
        self.width_spin.setEnabled(False)
        self.height_spin = QSpinBox()
        self.height_spin.setRange(1, 5000)
        self.height_spin.setValue(500)
        self.height_spin.setPrefix("高: ")
        self.height_spin.setEnabled(False)
        self.resize_layout.addWidget(self.resize_check)
        self.resize_layout.addWidget(self.width_spin)
        self.resize_layout.addWidget(self.height_spin)
        self.settings_layout.addLayout(self.resize_layout)
        
        self.right_layout.addWidget(self.settings_group)
        
        # Action Buttons
        self.action_layout = QHBoxLayout()
        self.preview_gif_btn = QPushButton("预览 GIF")
        self.preview_gif_btn.clicked.connect(self.preview_gif)
        self.generate_btn = QPushButton("生成 GIF")
        self.generate_btn.setStyleSheet("font-weight: bold; padding: 10px;")
        self.generate_btn.clicked.connect(self.generate_gif)
        
        self.action_layout.addWidget(self.preview_gif_btn)
        self.action_layout.addWidget(self.generate_btn)
        self.right_layout.addLayout(self.action_layout)
        
        self.splitter.addWidget(self.right_panel)
        self.splitter.setSizes([300, 700])

    def add_images(self, paths):
        valid_extensions = ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.tiff')
        for path in paths:
            if path.lower().endswith(valid_extensions):
                item = QListWidgetItem(os.path.basename(path))
                item.setData(Qt.UserRole, path)
                item.setToolTip(path)
                self.image_list.addItem(item)
    
    def browse_images(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择图片", "", "Images (*.png *.jpg *.jpeg *.bmp *.gif *.tiff)"
        )
        if files:
            self.add_images(files)

    def remove_selected_images(self):
        for item in self.image_list.selectedItems():
            self.image_list.takeItem(self.image_list.row(item))
            
    def clear_all_images(self):
        self.image_list.clear()
        self.preview_label.clear()
        self.preview_label.setText("未选择图片")

    def display_selected_image(self, item):
        path = item.data(Qt.UserRole)
        if path and os.path.exists(path):
            pixmap = QPixmap(path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    self.preview_label.size(), 
                    Qt.KeepAspectRatio, 
                    Qt.SmoothTransformation
                )
                self.preview_label.setPixmap(scaled_pixmap)
            else:
                self.preview_label.setText("无法加载图片")

    def toggle_loop_spin(self, checked):
        self.loop_spin.setEnabled(not checked)

    def toggle_resize_spin(self, checked):
        self.width_spin.setEnabled(checked)
        self.height_spin.setEnabled(checked)

    def get_settings(self):
        duration = self.duration_spin.value()
        loop = 0 if self.loop_check.isChecked() else self.loop_spin.value()
        resize = None
        if self.resize_check.isChecked():
            resize = (self.width_spin.value(), self.height_spin.value())
        return duration, loop, resize

    def get_image_paths(self):
        paths = []
        for i in range(self.image_list.count()):
            item = self.image_list.item(i)
            paths.append(item.data(Qt.UserRole))
        return paths

    def preview_gif(self):
        paths = self.get_image_paths()
        if not paths:
            QMessageBox.warning(self, "警告", "没有可预览的图片。")
            return

        import tempfile
        temp_gif = os.path.join(tempfile.gettempdir(), "preview_temp.gif")
        
        duration, loop, resize = self.get_settings()
        
        try:
            GifGenerator.create_gif(paths, temp_gif, duration, loop, resize)
            
            self.movie = QMovie(temp_gif)
            if self.movie.isValid():
                self.preview_label.setMovie(self.movie)
                self.movie.start()
            else:
                QMessageBox.warning(self, "错误", "无法加载预览 GIF。")
                
        except Exception as e:
            QMessageBox.critical(self, "错误", str(e))

    def generate_gif(self):
        paths = self.get_image_paths()
        if not paths:
            QMessageBox.warning(self, "警告", "没有可生成的图片。")
            return

        output_path, _ = QFileDialog.getSaveFileName(
            self, "保存 GIF", "", "GIF Files (*.gif)"
        )
        
        if output_path:
            if not output_path.lower().endswith('.gif'):
                output_path += '.gif'
                
            duration, loop, resize = self.get_settings()
            
            try:
                GifGenerator.create_gif(paths, output_path, duration, loop, resize)
                QMessageBox.information(self, "成功", f"GIF 已保存至 {output_path}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"生成 GIF 失败: {e}")

class GifExtractorWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.layout = QVBoxLayout(self)
        self.layout.setAlignment(Qt.AlignTop)
        self.layout.setSpacing(20)
        self.layout.setContentsMargins(20, 20, 20, 20)

        # Input Area
        self.input_group = QGroupBox("1. 选择 GIF 文件")
        self.input_layout = QHBoxLayout(self.input_group)
        
        self.input_path = QLineEdit()
        self.input_path.setReadOnly(True)
        self.input_path.setPlaceholderText("请选择或拖入 GIF 文件...")
        
        self.browse_btn = QPushButton("浏览...")
        self.browse_btn.clicked.connect(self.browse_gif)
        
        self.input_layout.addWidget(self.input_path)
        self.input_layout.addWidget(self.browse_btn)
        self.layout.addWidget(self.input_group)

        # Preview Area
        self.preview_group = QGroupBox("预览 (支持拖入文件)")
        self.preview_layout = QVBoxLayout(self.preview_group)
        self.preview_label = QLabel("未选择文件")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumSize(400, 300)
        self.preview_label.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ccc;")
        self.preview_layout.addWidget(self.preview_label)
        self.layout.addWidget(self.preview_group)

        # Output Area
        self.output_group = QGroupBox("2. 输出设置")
        self.output_layout = QHBoxLayout(self.output_group)
        
        self.output_path = QLineEdit()
        self.output_path.setReadOnly(True)
        self.output_path.setPlaceholderText("请选择保存文件夹...")
        
        self.browse_out_btn = QPushButton("选择文件夹...")
        self.browse_out_btn.clicked.connect(self.browse_output)
        
        self.output_layout.addWidget(self.output_path)
        self.output_layout.addWidget(self.browse_out_btn)
        self.layout.addWidget(self.output_group)

        # Action Area
        self.extract_btn = QPushButton("开始拆解")
        self.extract_btn.setStyleSheet("font-weight: bold; padding: 15px; font-size: 14px;")
        self.extract_btn.clicked.connect(self.extract_frames)
        self.layout.addWidget(self.extract_btn)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and urls[0].toLocalFile().lower().endswith('.gif'):
                event.accept()
            else:
                event.ignore()
        else:
            event.ignore()

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                file_path = urls[0].toLocalFile()
                if file_path.lower().endswith('.gif'):
                    self.input_path.setText(file_path)
                    self.preview_gif(file_path)
                    # Auto set output path
                    dir_name = os.path.dirname(file_path)
                    base_name = os.path.splitext(os.path.basename(file_path))[0]
                    self.output_path.setText(os.path.join(dir_name, base_name + "_frames"))

    def browse_gif(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择 GIF 文件", "", "GIF Files (*.gif)"
        )
        if file_path:
            self.input_path.setText(file_path)
            self.preview_gif(file_path)
            # Auto set output path to a folder named after the gif
            dir_name = os.path.dirname(file_path)
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            self.output_path.setText(os.path.join(dir_name, base_name + "_frames"))

    def preview_gif(self, path):
        self.movie = QMovie(path)
        if self.movie.isValid():
            self.preview_label.setMovie(self.movie)
            self.movie.start()
        else:
            self.preview_label.setText("无法加载 GIF")

    def browse_output(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择保存文件夹")
        if dir_path:
            self.output_path.setText(dir_path)

    def extract_frames(self):
        gif_path = self.input_path.text()
        output_dir = self.output_path.text()

        if not gif_path or not os.path.exists(gif_path):
            QMessageBox.warning(self, "警告", "请先选择有效的 GIF 文件。")
            return
        
        if not output_dir:
            QMessageBox.warning(self, "警告", "请选择保存文件夹。")
            return

        try:
            GifGenerator.extract_frames(gif_path, output_dir)
            QMessageBox.information(self, "成功", f"GIF 拆解完成！\n保存在: {output_dir}")
            # Open the folder
            os.startfile(output_dir)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"拆解失败: {e}")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Python GIF 制作工具")
        self.resize(1000, 700)
        
        # Apply a clean style
        QApplication.setStyle(QStyleFactory.create("Fusion"))
        
        # Modern Stylesheet
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QGroupBox {
                font-weight: bold;
                border: 1px solid #dcdcdc;
                border-radius: 5px;
                margin-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
                color: #333;
            }
            QPushButton {
                background-color: #007bff;
                color: white;
                border-radius: 4px;
                padding: 6px 12px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #0069d9;
            }
            QPushButton:pressed {
                background-color: #0056b3;
            }
            QListWidget {
                border: 1px solid #ccc;
                border-radius: 4px;
                background-color: white;
                padding: 5px;
            }
            QLabel {
                color: #333;
            }
            QTabWidget::pane { 
                border: 1px solid #C2C7CB;
                background: white;
            }
            QTabWidget::tab-bar {
                left: 5px; 
            }
            QTabBar::tab {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                                            stop: 0 #E1E1E1, stop: 0.4 #DDDDDD,
                                            stop: 0.5 #D8D8D8, stop: 1.0 #D3D3D3);
                border: 1px solid #C4C4C3;
                border-bottom-color: #C2C7CB; 
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                min-width: 8ex;
                padding: 8px 12px;
                margin-right: 2px;
            }
            QTabBar::tab:selected, QTabBar::tab:hover {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                                            stop: 0 #fafafa, stop: 0.4 #f4f4f4,
                                            stop: 0.5 #e7e7e7, stop: 1.0 #fafafa);
            }
            QTabBar::tab:selected {
                border-color: #9B9B9B;
                border-bottom-color: #C2C7CB; 
            }
        """)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        
        self.creator_tab = GifCreatorWidget()
        self.extractor_tab = GifExtractorWidget()
        
        self.tabs.addTab(self.creator_tab, "GIF 制作")
        self.tabs.addTab(self.extractor_tab, "GIF 拆解")

