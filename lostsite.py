#!/usr/bin/env python3
"""LostSite — a private, local museum for screenshots of the web."""

from __future__ import annotations

import shutil
import sqlite3
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QFileDialog, QFormLayout, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QPushButton, QScrollArea, QSizePolicy, QTextEdit, QVBoxLayout, QWidget,
)


APP_DIR = Path.home() / ".local" / "share" / "lostsite"
IMAGE_DIR = APP_DIR / "images"
DB_PATH = APP_DIR / "lostsite.db"


@dataclass
class Entry:
    id: int
    title: str
    url: str
    note: str
    tags: str
    category: str
    image_path: str
    created_at: str


class MuseumDB:
    def __init__(self, db_path: Path = DB_PATH):
        APP_DIR.mkdir(parents=True, exist_ok=True)
        IMAGE_DIR.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                url TEXT NOT NULL DEFAULT '',
                note TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT 'Diğer',
                image_path TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        self.conn.commit()

    def add(self, title: str, url: str, note: str, tags: str,
            category: str, source_image: str) -> int:
        source = Path(source_image)
        suffix = source.suffix.lower() if source.suffix else ".png"
        destination = IMAGE_DIR / f"{uuid.uuid4().hex}{suffix}"
        shutil.copy2(source, destination)
        cursor = self.conn.execute(
            "INSERT INTO entries(title,url,note,tags,category,image_path,created_at) "
            "VALUES(?,?,?,?,?,?,?)",
            (title.strip(), url.strip(), note.strip(), tags.strip(), category,
             str(destination), datetime.now().isoformat(timespec="seconds")),
        )
        self.conn.commit()
        return int(cursor.lastrowid)

    def list(self, search: str = "", category: str = "Tümü") -> list[Entry]:
        sql = "SELECT * FROM entries WHERE 1=1"
        args: list[str] = []
        if search.strip():
            sql += " AND (title LIKE ? OR url LIKE ? OR note LIKE ? OR tags LIKE ?)"
            term = f"%{search.strip()}%"
            args.extend([term] * 4)
        if category != "Tümü":
            sql += " AND category = ?"
            args.append(category)
        sql += " ORDER BY id DESC"
        return [Entry(**dict(row)) for row in self.conn.execute(sql, args)]

    def delete(self, entry: Entry) -> None:
        self.conn.execute("DELETE FROM entries WHERE id = ?", (entry.id,))
        self.conn.commit()
        image = Path(entry.image_path)
        if image.is_file() and image.parent == IMAGE_DIR:
            image.unlink(missing_ok=True)


class AddDialog(QDialog):
    saved = Signal()

    def __init__(self, db: MuseumDB, parent=None):
        super().__init__(parent)
        self.db = db
        self.image_path = ""
        self.setWindowTitle("Yeni eser ekle")
        self.setMinimumWidth(560)
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(18)

        heading = QLabel("Müzeye yeni bir eser ekle")
        heading.setObjectName("dialogTitle")
        sub = QLabel("Yalnızca senin seçtiğin görsel ve bilgiler kaydedilir.")
        sub.setObjectName("muted")
        root.addWidget(heading)
        root.addWidget(sub)

        self.preview = QLabel("Ekran görüntüsü seç")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumHeight(190)
        self.preview.setObjectName("dropZone")
        select = QPushButton("Görsel seç")
        select.clicked.connect(self.pick_image)
        root.addWidget(self.preview)
        root.addWidget(select, alignment=Qt.AlignLeft)

        form = QFormLayout()
        form.setSpacing(13)
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Örn. Eski YouTube ana sayfası")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("İsteğe bağlı")
        self.category_input = QComboBox()
        self.category_input.addItems(["Sosyal Medya", "Blog", "Haber", "Tasarım", "Nostalji", "Diğer"])
        self.tags_input = QLineEdit()
        self.tags_input.setPlaceholderText("eski web, 2012, tasarım")
        self.note_input = QTextEdit()
        self.note_input.setPlaceholderText("Bu sayfayı neden saklamak istiyorsun?")
        self.note_input.setMaximumHeight(100)
        form.addRow("Başlık *", self.title_input)
        form.addRow("Bağlantı", self.url_input)
        form.addRow("Kategori", self.category_input)
        form.addRow("Etiketler", self.tags_input)
        form.addRow("Not", self.note_input)
        root.addLayout(form)

        actions = QHBoxLayout()
        cancel = QPushButton("Vazgeç")
        cancel.setObjectName("secondary")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Müzeye ekle")
        save.clicked.connect(self.save)
        actions.addStretch()
        actions.addWidget(cancel)
        actions.addWidget(save)
        root.addLayout(actions)

    def pick_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Ekran görüntüsü seç", str(Path.home()),
            "Görseller (*.png *.jpg *.jpeg *.webp *.bmp)"
        )
        if path:
            self.image_path = path
            pixmap = QPixmap(path)
            self.preview.setPixmap(pixmap.scaled(
                490, 190, Qt.KeepAspectRatio, Qt.SmoothTransformation
            ))

    def save(self):
        title = self.title_input.text().strip()
        if not title or not self.image_path:
            QMessageBox.warning(self, "Eksik bilgi", "Başlık ve ekran görüntüsü gerekli.")
            return
        self.db.add(title, self.url_input.text(), self.note_input.toPlainText(),
                    self.tags_input.text(), self.category_input.currentText(),
                    self.image_path)
        self.saved.emit()
        self.accept()


class EntryCard(QFrame):
    opened = Signal(object)

    def __init__(self, entry: Entry):
        super().__init__()
        self.entry = entry
        self.setObjectName("card")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedWidth(292)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 15)
        layout.setSpacing(9)
        image = QLabel()
        image.setObjectName("cardImage")
        image.setFixedSize(272, 166)
        image.setAlignment(Qt.AlignCenter)
        pixmap = QPixmap(entry.image_path)
        if pixmap.isNull():
            image.setText("Görsel bulunamadı")
        else:
            image.setPixmap(pixmap.scaled(272, 166, Qt.KeepAspectRatioByExpanding,
                                          Qt.SmoothTransformation))
        title = QLabel(entry.title)
        title.setObjectName("cardTitle")
        title.setWordWrap(True)
        meta = QLabel(f"{entry.category}  •  {entry.created_at[:10]}")
        meta.setObjectName("muted")
        layout.addWidget(image)
        layout.addWidget(title)
        layout.addWidget(meta)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.opened.emit(self.entry)
        super().mousePressEvent(event)


class DetailDialog(QDialog):
    deleted = Signal()

    def __init__(self, db: MuseumDB, entry: Entry, parent=None):
        super().__init__(parent)
        self.db, self.entry = db, entry
        self.setWindowTitle(entry.title)
        self.resize(850, 670)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        image = QLabel()
        image.setAlignment(Qt.AlignCenter)
        image.setMinimumHeight(390)
        image.setObjectName("detailImage")
        pixmap = QPixmap(entry.image_path)
        image.setPixmap(pixmap.scaled(790, 390, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        root.addWidget(image)
        title = QLabel(entry.title)
        title.setObjectName("dialogTitle")
        root.addWidget(title)
        root.addWidget(QLabel(f"{entry.category}  •  {entry.created_at.replace('T', ' ')}"), alignment=Qt.AlignLeft)
        if entry.tags:
            tags = QLabel("#" + entry.tags.replace(",", "  #"))
            tags.setObjectName("accentText")
            root.addWidget(tags)
        if entry.note:
            note = QLabel(entry.note)
            note.setWordWrap(True)
            note.setObjectName("note")
            root.addWidget(note)
        actions = QHBoxLayout()
        if entry.url:
            visit = QPushButton("Bağlantıyı aç")
            visit.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(entry.url)))
            actions.addWidget(visit)
        actions.addStretch()
        delete = QPushButton("Kaydı sil")
        delete.setObjectName("danger")
        delete.clicked.connect(self.remove)
        actions.addWidget(delete)
        root.addLayout(actions)

    def remove(self):
        answer = QMessageBox.question(
            self, "Kaydı sil",
            f"‘{self.entry.title}’ kaydı ve uygulama içindeki görsel silinsin mi?"
        )
        if answer == QMessageBox.Yes:
            self.db.delete(self.entry)
            self.deleted.emit()
            self.accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = MuseumDB()
        self.setWindowTitle("LostSite")
        self.setMinimumSize(1050, 700)
        self.resize(1250, 800)
        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(235)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(24, 30, 24, 24)
        logo = QLabel("LOST\nSITE")
        logo.setObjectName("logo")
        tagline = QLabel("Kişisel internet müzen")
        tagline.setObjectName("muted")
        side.addWidget(logo)
        side.addWidget(tagline)
        side.addSpacing(32)
        privacy = QLabel("● YEREL VE ÖZEL")
        privacy.setObjectName("privacy")
        side.addWidget(privacy)
        side.addStretch()
        info = QLabel("Otomatik tarama yok.\nBulut yok. Takip yok.")
        info.setObjectName("muted")
        info.setWordWrap(True)
        side.addWidget(info)
        outer.addWidget(sidebar)

        content = QWidget()
        main = QVBoxLayout(content)
        main.setContentsMargins(34, 30, 34, 30)
        main.setSpacing(20)
        header = QHBoxLayout()
        headings = QVBoxLayout()
        self.heading = QLabel("Müze koleksiyonun")
        self.heading.setObjectName("pageTitle")
        self.count_label = QLabel()
        self.count_label.setObjectName("muted")
        headings.addWidget(self.heading)
        headings.addWidget(self.count_label)
        add = QPushButton("＋  Yeni eser")
        add.setMinimumHeight(44)
        add.clicked.connect(self.open_add)
        header.addLayout(headings)
        header.addStretch()
        header.addWidget(add)
        main.addLayout(header)

        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Başlık, bağlantı, not veya etiket ara…")
        self.search.setMinimumHeight(42)
        self.search.textChanged.connect(self.refresh)
        self.category = QComboBox()
        self.category.addItems(["Tümü", "Sosyal Medya", "Blog", "Haber", "Tasarım", "Nostalji", "Diğer"])
        self.category.setMinimumHeight(42)
        self.category.currentTextChanged.connect(self.refresh)
        filters.addWidget(self.search, 1)
        filters.addWidget(self.category)
        main.addLayout(filters)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        self.gallery_widget = QWidget()
        self.gallery = QGridLayout(self.gallery_widget)
        self.gallery.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.gallery.setHorizontalSpacing(18)
        self.gallery.setVerticalSpacing(18)
        scroll.setWidget(self.gallery_widget)
        main.addWidget(scroll, 1)
        outer.addWidget(content, 1)
        self.refresh()

    def open_add(self):
        dialog = AddDialog(self.db, self)
        dialog.saved.connect(self.refresh)
        dialog.exec()

    def open_detail(self, entry: Entry):
        dialog = DetailDialog(self.db, entry, self)
        dialog.deleted.connect(self.refresh)
        dialog.exec()

    def refresh(self):
        while self.gallery.count():
            item = self.gallery.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        entries = self.db.list(self.search.text(), self.category.currentText())
        self.count_label.setText(f"{len(entries)} eser güvenle cihazında saklanıyor")
        if not entries:
            empty = QLabel("Henüz burada bir şey yok.\nİlk internet hatıranı müzeye ekle.")
            empty.setObjectName("empty")
            empty.setAlignment(Qt.AlignCenter)
            empty.setMinimumHeight(350)
            self.gallery.addWidget(empty, 0, 0, 1, 3)
            return
        columns = max(1, (self.width() - 320) // 310)
        for index, entry in enumerate(entries):
            card = EntryCard(entry)
            card.opened.connect(self.open_detail)
            self.gallery.addWidget(card, index // columns, index % columns)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "gallery"):
            self.refresh()


STYLE = """
* { font-family: 'Inter', 'Noto Sans', sans-serif; font-size: 14px; color: #e9e7e2; }
QMainWindow, QDialog, QWidget { background: #111310; }
#sidebar { background: #181b17; border-right: 1px solid #292d27; }
#logo { font-size: 31px; font-weight: 900; letter-spacing: 5px; color: #f2efdf; line-height: 0.8; }
#pageTitle { font-size: 27px; font-weight: 750; }
#dialogTitle { font-size: 22px; font-weight: 750; }
#muted { color: #8f968a; font-size: 12px; }
#privacy { color: #9cd67b; font-weight: 700; font-size: 11px; letter-spacing: 1px; }
#accentText { color: #a7dc88; }
QLineEdit, QTextEdit, QComboBox { background: #1b1e1a; border: 1px solid #343a31; border-radius: 9px; padding: 9px 12px; selection-background-color: #739f5d; }
QLineEdit:focus, QTextEdit:focus, QComboBox:focus { border: 1px solid #8cbd70; }
QPushButton { background: #9acb7c; color: #10140e; border: none; border-radius: 9px; padding: 10px 17px; font-weight: 700; }
QPushButton:hover { background: #afe18f; }
QPushButton#secondary { background: #292d27; color: #dddcd5; }
QPushButton#danger { background: #422523; color: #ffb1aa; }
#card { background: #1a1d19; border: 1px solid #2b3029; border-radius: 13px; }
#card:hover { border: 1px solid #7aa461; background: #1f231e; }
#cardImage, #detailImage { background: #0c0e0c; border-radius: 8px; color: #686e64; }
#cardTitle { font-size: 15px; font-weight: 700; }
#dropZone { background: #171a16; border: 2px dashed #41483d; border-radius: 12px; color: #80877c; }
#note { background: #191c18; border-left: 3px solid #89b76d; padding: 12px; }
#empty { color: #697066; font-size: 17px; }
QScrollArea { background: transparent; }
QScrollBar:vertical { background: transparent; width: 9px; }
QScrollBar::handle:vertical { background: #3a4036; border-radius: 4px; min-height: 25px; }
"""


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("LostSite")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    palette = app.palette()
    palette.setColor(palette.ColorRole.Highlight, QColor("#89b76d"))
    app.setPalette(palette)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
