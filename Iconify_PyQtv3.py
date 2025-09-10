import os
import ctypes
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QDialogButtonBox,
    QGraphicsView, QGraphicsScene, QGraphicsPixmapItem
)
from PyQt6.QtGui import QPixmap, QTransform
from PyQt6.QtCore import Qt, QPointF

def create_icon_storage_directory():
    """Creates a hidden directory in the user's home folder to store icons."""
    storage_dir = os.path.join(os.path.expanduser('~'), '.icon_storage')
    try:
        os.makedirs(storage_dir, exist_ok=True)
        # Set the hidden attribute for the folder on Windows
        if os.name == 'nt':
            ctypes.windll.kernel32.SetFileAttributesW(storage_dir, 2) # 2 for hidden
        return True, storage_dir
    except Exception as e:
        return False, str(e)

def apply_icon_to_folder(folder_path, icon_path):
    """Applies a custom icon to a folder on Windows."""
    if os.name != 'nt':
        return False, "This feature is only available on Windows."

    desktop_ini_path = os.path.join(folder_path, 'desktop.ini')
    try:
        # Make the folder a system folder
        ctypes.windll.kernel32.SetFileAttributesW(folder_path, ctypes.windll.kernel32.GetFileAttributesW(folder_path) | 4) # 4 for system

        # Write to desktop.ini
        with open(desktop_ini_path, 'w') as f:
            f.write('[.ShellClassInfo]\n')
            f.write(f'IconResource={os.path.abspath(icon_path)},0\n')

        # Set attributes for desktop.ini to hidden and system
        ctypes.windll.kernel32.SetFileAttributesW(desktop_ini_path, 6) # 2 for hidden + 4 for system

        # Notify the shell of the change
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x1000, None, None)

        return True, "Icon applied successfully."
    except Exception as e:
        return False, f"Failed to apply icon: {e}"

class ImageEditorDialog(QDialog):
    def __init__(self, image_path, template_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Image")
        self.setFixedSize(500, 500)

        self.image_path = image_path
        self.template_path = template_path

        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPixmap.RenderHint.SmoothPixmapTransform)
        self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)

        # Load template and image
        self.template_pixmap = QPixmap(self.template_path)
        self.image_pixmap = QPixmap(self.image_path)

        # Add template as background
        self.template_item = QGraphicsPixmapItem(self.template_pixmap)
        self.scene.addItem(self.template_item)

        # Add image as foreground
        self.image_item = QGraphicsPixmapItem(self.image_pixmap)
        self.scene.addItem(self.image_item)

        self.image_item.setFlag(QGraphicsPixmapItem.GraphicsItemFlag.ItemIsMovable)

        # Initial state
        self.scale_factor = 1.0
        self.image_item.setPos(0, 0)

        # Layout
        layout = QVBoxLayout()
        layout.addWidget(self.view)

        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        self.setLayout(layout)

    def wheelEvent(self, event):
        # Zoom in/out with the mouse wheel
        zoom_in_factor = 1.15
        zoom_out_factor = 1 / zoom_in_factor

        if event.angleDelta().y() > 0:
            self.scale_factor *= zoom_in_factor
        else:
            self.scale_factor *= zoom_out_factor

        self.image_item.setScale(self.scale_factor)

    def get_image_state(self):
        return self.image_item.pos(), self.image_item.scale()

    def accept(self):
        # Here you can store the final state if needed before closing
        super().accept()
