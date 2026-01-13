import sys
import os
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QListWidget, QPushButton, QLabel, QFileDialog, 
                             QSpinBox, QDoubleSpinBox, QCheckBox, QGroupBox, 
                             QMessageBox, QSplitter, QAbstractItemView, QListWidgetItem,
                             QStyleFactory, QApplication)
from PyQt5.QtCore import Qt, QSize, QMimeData, QUrl, pyqtSignal
from PyQt5.QtGui import QPixmap, QIcon, QDrag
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
        """)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        self.layout = QHBoxLayout(self.central_widget)
        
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
                # Check if already exists? Maybe allow duplicates for frames.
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

        # Generate a temporary GIF for preview
        import tempfile
        temp_gif = os.path.join(tempfile.gettempdir(), "preview_temp.gif")
        
        duration, loop, resize = self.get_settings()
        
        try:
            GifGenerator.create_gif(paths, temp_gif, duration, loop, resize)
            
            # Show in a dialog or the preview area
            # Using QMovie to play gif
            from PyQt5.QtGui import QMovie
            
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

