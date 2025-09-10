# FILE: iconify_batch.py

import sys
import os
import ctypes
from PIL import Image, ImageOps, ImageFilter

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QFileDialog, QMessageBox, QDialog, QDialogButtonBox, QCheckBox,
    QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView
)
from PyQt6.QtGui import QPixmap, QIcon, QDragEnterEvent, QDropEvent
from PyQt6.QtCore import Qt, QSize, QUrl

from Iconify_PyQtv3 import ImageEditorDialog, apply_icon_to_folder, create_icon_storage_directory

class IconifyItem:
    def __init__(self, image_path):
        self.image_path = image_path
        self.folder_path = None
        self.image_state = None

class BatchIconify(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Iconify Batch Mode")
        self.setMinimumSize(800, 500) # Changed to minimum size
        self.setAcceptDrops(True)

        self.items = []
        self.template_path = None

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Image", "Image Name", "Folder", "Edited"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.doubleClicked.connect(self.edit_item) # Edit on double click
        layout.addWidget(self.table)

        top_layout = QHBoxLayout()
        self.template_label = QLineEdit("No template selected")
        self.template_label.setReadOnly(True)
        btn_template = QPushButton("Select Template")
        btn_template.clicked.connect(self.select_template)
        top_layout.addWidget(self.template_label)
        top_layout.addWidget(btn_template)
        layout.addLayout(top_layout)

        btn_row1 = QHBoxLayout()
        btn_add_images = QPushButton("Add Images")
        btn_add_images.clicked.connect(self.add_images)
        btn_clear_images = QPushButton("Clear Images")
        btn_clear_images.clicked.connect(self.clear_all)
        btn_row1.addWidget(btn_add_images)
        btn_row1.addWidget(btn_clear_images)
        layout.addLayout(btn_row1)

        btn_row2 = QHBoxLayout()
        btn_add_folders = QPushButton("Add Folders")
        btn_add_folders.clicked.connect(self.add_folders)
        btn_clear_folders = QPushButton("Clear Folders")
        btn_clear_folders.clicked.connect(self.clear_folders)
        btn_row2.addWidget(btn_add_folders)
        btn_row2.addWidget(btn_clear_folders)
        layout.addLayout(btn_row2)

        self.shadow_checkbox = QCheckBox("Add 3D Shadow")
        self.shadow_checkbox.setChecked(True)
        layout.addWidget(self.shadow_checkbox)

        btn_edit = QPushButton("Edit All")
        btn_edit.clicked.connect(self.edit_all)
        layout.addWidget(btn_edit)

        btn_process = QPushButton("Generate and Apply Icons")
        btn_process.clicked.connect(self.batch_process)
        layout.addWidget(btn_process)

    def refresh_table(self):
        self.table.setRowCount(0)
        for item in self.items:
            folder = item.folder_path if item.folder_path else "[Not Set]"
            edited = "✔" if item.image_state else "✘"
            row = self.table.rowCount()
            self.table.insertRow(row)

            thumb = QPixmap(item.image_path).scaled(QSize(40, 40), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            item_thumb = QTableWidgetItem()
            item_thumb.setIcon(QIcon(thumb))
            self.table.setItem(row, 0, item_thumb)
            self.table.setItem(row, 1, QTableWidgetItem(os.path.basename(item.image_path)))
            self.table.setItem(row, 2, QTableWidgetItem(folder))
            self.table.setItem(row, 3, QTableWidgetItem(edited))

    def select_template(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Template", "", "Image Files (*.png)")
        if path:
            self.template_path = path
            self.template_label.setText(os.path.basename(path))

    def add_images(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Select Images", "", "Images (*.png *.jpg *.jpeg)")
        if paths:
            for path in paths:
                self.items.append(IconifyItem(path))
            self.refresh_table()

    def add_folders(self):
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "No Image Selected", "Please select an image from the list to assign a folder to.")
            return

        path = QFileDialog.getExistingDirectory(self, "Select Folder")
        if path:
            for index in selected_rows:
                self.items[index.row()].folder_path = path
            self.refresh_table()

    def clear_all(self):
        self.items.clear()
        self.refresh_table()

    def clear_folders(self):
        for item in self.items:
            item.folder_path = None
        self.refresh_table()

    def edit_item(self, index):
        if not self.template_path:
            QMessageBox.warning(self, "Missing Template", "Select a template before editing.")
            return

        item = self.items[index.row()]
        editor = ImageEditorDialog(item.image_path, self.template_path, self)
        if editor.exec():
            item.image_state = editor.get_image_state()
        self.refresh_table()

    def edit_all(self):
        if not self.template_path:
            QMessageBox.warning(self, "Missing Template", "Select a template before editing.")
            return
        for item in self.items:
            editor = ImageEditorDialog(item.image_path, self.template_path, self)
            if editor.exec():
                item.image_state = editor.get_image_state()
        self.refresh_table()

    def batch_process(self):
        if not self.template_path:
            QMessageBox.warning(self, "Incomplete", "Please select a template.")
            return

        if not any(item.image_state for item in self.items):
            QMessageBox.warning(self, "Incomplete", "Edit at least one image before generating icons.")
            return

        success, storage_dir = create_icon_storage_directory()
        if not success:
            QMessageBox.critical(self, "Error", storage_dir)
            return

        for item in self.items:
            if not item.folder_path or not item.image_state:
                continue

            try:
                pos, scale = item.image_state
                template_pil = Image.open(self.template_path).convert("RGBA")
                user_img = Image.open(item.image_path).convert("RGBA")

                bg_img = ImageOps.fit(user_img, template_pil.size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(15))
                template_mask = template_pil.getchannel('A')
                bg_img.putalpha(template_mask)

                scaled_width = int(template_pil.width * (user_img.width / user_img.height) / (template_pil.width / template_pil.height))
                scaled_height = template_pil.height
                if scaled_width < template_pil.width:
                    scaled_width = template_pil.width
                    scaled_height = int(template_pil.height * (user_img.height / user_img.width) * (template_pil.width / template_pil.width))

                fg_img = user_img.resize((scaled_width, scaled_height), Image.LANCZOS)
                final_size = (int(fg_img.width * scale), int(fg_img.height * scale))
                fg_img = fg_img.resize(final_size, Image.LANCZOS)

                fg_canvas = Image.new("RGBA", template_pil.size, (0, 0, 0, 0))
                paste_x, paste_y = int(pos.x()), int(pos.y())
                fg_canvas.paste(fg_img, (paste_x, paste_y), fg_img)

                final_image = Image.alpha_composite(bg_img, fg_canvas)
                final_image.putalpha(template_mask)
                final_image = Image.composite(final_image, Image.new("RGBA", final_image.size, (0, 0, 0, 0)), template_mask)

                if self.shadow_checkbox.isChecked():
                    shadow_offset = (8, 8)
                    shadow_layer = Image.new("RGBA", final_image.size, (0, 0, 0, 255))
                    shadow_layer.putalpha(template_mask)
                    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(5))
                    shadow_canvas = Image.new("RGBA", (final_image.width + shadow_offset[0], final_image.height + shadow_offset[1]), (0, 0, 0, 0))
                    shadow_canvas.paste(shadow_layer, shadow_offset, shadow_layer)
                    shadow_canvas.paste(final_image, (0, 0), final_image)
                    final_image = shadow_canvas

                base_name = os.path.splitext(os.path.basename(item.image_path))[0]
                ico_path = os.path.join(storage_dir, f"icon_{base_name}.ico")
                final_image.save(ico_path, format='ICO', sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

                ok, msg = apply_icon_to_folder(item.folder_path, ico_path)
                if not ok:
                    QMessageBox.warning(self, "Failed", msg)

            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed processing {item.image_path}: {e}")
                continue

        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x1000, None, None)
        QMessageBox.information(self, "Done", "Batch iconify complete.")

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls() and self.table.underMouse():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            path = url.toLocalFile()

            # Get the row at the drop position
            drop_pos = event.position().toPoint()
            row = self.table.rowAt(drop_pos.y() - self.table.horizontalHeader().height())

            if os.path.isdir(path):
                if row >= 0:
                    # Assign folder to the item at the dropped row
                    self.items[row].folder_path = path
            elif os.path.isfile(path) and path.lower().endswith((".png", ".jpg", ".jpeg")):
                # Add new image item
                self.items.append(IconifyItem(path))
        self.refresh_table()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = BatchIconify()
    win.show()
    sys.exit(app.exec())
