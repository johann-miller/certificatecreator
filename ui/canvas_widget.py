"""Design canvas. Renders reference image, text fields, lines, and image elements."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QFont, QPen
from PyQt6.QtWidgets import (
    QGraphicsItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
)

from core.field import FieldKind, TextField
from core.image_element import ImageElement
from core.image_loader import load_reference_pixmap
from core.layout_model import LayoutModel
from core.line import LineElement
from core.reference_transform import ReferenceTransform

from .line_item import LineItem
from .reference_image_item import ReferenceImageItem


CANVAS_BASE_WIDTH = 900  # pixels — page rendered at this width on screen


class CanvasWidget(QGraphicsView):
    fieldSelected = pyqtSignal(int)
    fieldMoved = pyqtSignal(int, float, float)
    lineMoved = pyqtSignal(int, float, float, float, float)
    # index, x_pct, y_pct, width_pct, height_pct, rotation_deg
    imageMoved = pyqtSignal(int, float, float, float, float, float)

    def __init__(self, model: LayoutModel) -> None:
        super().__init__()
        self._model = model
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setBackgroundBrush(QBrush(QColor("#cccccc")))

        self._page_rect_item: QGraphicsRectItem | None = None
        self._ref_item: ReferenceImageItem | None = None
        self._field_items: list[_FieldItem] = []
        self._line_items: list[LineItem] = []
        self._image_items: list[ReferenceImageItem] = []
        self._syncing_ref_from_model = False
        self._driving_field_update = False
        self._driving_line_update = False
        self._driving_image_update = False

        self._model.pageSizeChanged.connect(self._rebuild_page)
        self._model.referenceImageChanged.connect(self._rebuild_reference)
        self._model.referenceTransformChanged.connect(self._sync_reference_from_model)
        self._model.fieldsChanged.connect(self._rebuild_fields)
        self._model.fieldUpdated.connect(self._on_field_updated_from_model)
        self._model.linesChanged.connect(self._rebuild_lines)
        self._model.lineUpdated.connect(self._on_line_updated_from_model)
        self._model.imagesChanged.connect(self._rebuild_images)
        self._model.imageUpdated.connect(self._on_image_updated_from_model)

        self._rebuild_page()

    # ---------- zoom ----------

    def zoom_in(self) -> None:
        self.scale(1.25, 1.25)

    def zoom_out(self) -> None:
        self.scale(0.8, 0.8)

    def zoom_fit(self) -> None:
        if self._page_rect_item is not None:
            self.fitInView(self._page_rect_item, Qt.AspectRatioMode.KeepAspectRatio)

    def zoom_reset(self) -> None:
        self.resetTransform()

    def page_pixel_size(self) -> tuple[float, float]:
        w_mm, h_mm = self._model.page_size.to_mm()
        ratio = h_mm / w_mm if w_mm else 1.0
        return CANVAS_BASE_WIDTH, CANVAS_BASE_WIDTH * ratio

    def _rebuild_page(self) -> None:
        self._scene.clear()
        self._field_items.clear()
        self._line_items.clear()
        self._image_items.clear()
        self._ref_item = None
        w, h = self.page_pixel_size()
        self._page_rect_item = self._scene.addRect(
            QRectF(0, 0, w, h),
            QPen(QColor("#444"), 1),
            QBrush(QColor("white")),
        )
        margin = max(w, h) * 0.5
        self._scene.setSceneRect(-margin, -margin, w + 2 * margin, h + 2 * margin)
        self._rebuild_reference()
        self._rebuild_images()
        self._rebuild_lines()
        self._rebuild_fields()

    # ---------- reference image ----------

    def _rebuild_reference(self) -> None:
        if self._ref_item is not None:
            self._scene.removeItem(self._ref_item)
            self._ref_item = None
        path = self._model.reference_image_path
        if path is None:
            return
        try:
            pixmap = load_reference_pixmap(path)
        except Exception:
            return
        page_w, page_h = self.page_pixel_size()
        t = self._model.reference_transform
        item = ReferenceImageItem(pixmap, t.width_pct * page_w, t.height_pct * page_h)
        item.set_lock_aspect(t.lock_aspect)
        cx = (t.x_pct + t.width_pct / 2) * page_w
        cy = (t.y_pct + t.height_pct / 2) * page_h
        item.set_geometry(QPointF(cx, cy), t.width_pct * page_w, t.height_pct * page_h, t.rotation_deg)
        item.geometryChanged.connect(self._on_ref_geometry_changed)
        self._scene.addItem(item)
        self._ref_item = item

    def _sync_reference_from_model(self) -> None:
        if self._ref_item is None or self._syncing_ref_from_model:
            return
        page_w, page_h = self.page_pixel_size()
        t = self._model.reference_transform
        cx = (t.x_pct + t.width_pct / 2) * page_w
        cy = (t.y_pct + t.height_pct / 2) * page_h
        self._ref_item.set_lock_aspect(t.lock_aspect)
        self._ref_item.set_geometry(QPointF(cx, cy), t.width_pct * page_w, t.height_pct * page_h, t.rotation_deg)

    def _on_ref_geometry_changed(self) -> None:
        if self._ref_item is None:
            return
        page_w, page_h = self.page_pixel_size()
        if page_w <= 0 or page_h <= 0:
            return
        w = self._ref_item.image_width()
        h = self._ref_item.image_height()
        center = self._ref_item.scenePos()
        x_pct = (center.x() - w / 2) / page_w
        y_pct = (center.y() - h / 2) / page_h
        new_transform = ReferenceTransform(
            x_pct=x_pct,
            y_pct=y_pct,
            width_pct=w / page_w,
            height_pct=h / page_h,
            rotation_deg=self._ref_item.rotation(),
            lock_aspect=self._model.reference_transform.lock_aspect,
        )
        self._syncing_ref_from_model = True
        try:
            self._model.set_reference_transform(new_transform)
        finally:
            self._syncing_ref_from_model = False

    # ---------- text fields ----------

    def _rebuild_fields(self) -> None:
        for item in self._field_items:
            self._scene.removeItem(item)
        self._field_items.clear()
        w, h = self.page_pixel_size()
        for index, field in enumerate(self._model.fields):
            item = _FieldItem(index, field, w, h, self._on_field_moved)
            self._scene.addItem(item)
            self._field_items.append(item)

    def _on_field_moved(self, index: int, x_pct: float, y_pct: float) -> None:
        # Mark that the upcoming fieldUpdated comes from a live drag, so we
        # don't tear down the item that's still handling the mouse event.
        self._driving_field_update = True
        try:
            self.fieldMoved.emit(index, x_pct, y_pct)
        finally:
            self._driving_field_update = False

    def _on_field_updated_from_model(self, _index: int) -> None:
        if self._driving_field_update:
            return
        self._rebuild_fields()

    # ---------- lines ----------

    def _rebuild_lines(self) -> None:
        for item in self._line_items:
            self._scene.removeItem(item)
        self._line_items.clear()
        page_w, page_h = self.page_pixel_size()
        for index, line in enumerate(self._model.lines):
            item = LineItem(
                QPointF(line.x1_pct * page_w, line.y1_pct * page_h),
                QPointF(line.x2_pct * page_w, line.y2_pct * page_h),
                line.thickness_pt,
                line.color,
                center_on_page_h=line.center_on_page_h,
                page_w=page_w,
            )
            item.geometryChanged.connect(lambda idx=index: self._on_line_geometry_changed(idx))
            self._scene.addItem(item)
            self._line_items.append(item)

    def _on_line_geometry_changed(self, index: int) -> None:
        if not (0 <= index < len(self._line_items)):
            return
        page_w, page_h = self.page_pixel_size()
        if page_w <= 0 or page_h <= 0:
            return
        item = self._line_items[index]
        p1, p2 = item.endpoints_scene()
        self._driving_line_update = True
        try:
            self.lineMoved.emit(
                index,
                p1.x() / page_w, p1.y() / page_h,
                p2.x() / page_w, p2.y() / page_h,
            )
        finally:
            self._driving_line_update = False

    def _on_line_updated_from_model(self, _index: int) -> None:
        if self._driving_line_update:
            return
        self._rebuild_lines()

    # ---------- embedded images ----------

    def _rebuild_images(self) -> None:
        for item in self._image_items:
            self._scene.removeItem(item)
        self._image_items.clear()
        page_w, page_h = self.page_pixel_size()
        for index, img in enumerate(self._model.images):
            try:
                pixmap = load_reference_pixmap(Path(img.path))
            except Exception:
                continue  # skip missing / unreadable
            item = ReferenceImageItem(pixmap, img.width_pct * page_w, img.height_pct * page_h)
            item.set_lock_aspect(img.lock_aspect)
            cx = (img.x_pct + img.width_pct / 2) * page_w
            cy = (img.y_pct + img.height_pct / 2) * page_h
            item.set_geometry(QPointF(cx, cy), img.width_pct * page_w, img.height_pct * page_h, img.rotation_deg)
            item.setZValue(0.7)  # above ref image, below lines/fields
            item.geometryChanged.connect(lambda idx=index: self._on_image_geometry_changed(idx))
            self._scene.addItem(item)
            self._image_items.append(item)

    def _on_image_geometry_changed(self, index: int) -> None:
        if not (0 <= index < len(self._image_items)):
            return
        page_w, page_h = self.page_pixel_size()
        if page_w <= 0 or page_h <= 0:
            return
        item = self._image_items[index]
        w = item.image_width()
        h = item.image_height()
        center = item.scenePos()
        self._driving_image_update = True
        try:
            self.imageMoved.emit(
                index,
                (center.x() - w / 2) / page_w,
                (center.y() - h / 2) / page_h,
                w / page_w,
                h / page_h,
                item.rotation(),
            )
        finally:
            self._driving_image_update = False

    def _on_image_updated_from_model(self, _index: int) -> None:
        if self._driving_image_update:
            return
        self._rebuild_images()


class _FieldItem(QGraphicsSimpleTextItem):
    def __init__(
        self,
        index: int,
        field: TextField,
        page_w: float,
        page_h: float,
        on_moved,
    ) -> None:
        # Static fields preview their actual text; CSV fields show the column name.
        display = field.static_text if field.kind == FieldKind.STATIC and field.static_text else field.name
        super().__init__(display)
        self._index = index
        self._field = field
        self._page_w = page_w
        self._page_h = page_h
        self._on_moved = on_moved
        self.setZValue(1)
        qfont = QFont(field.font_family, int(field.font_size_pt))
        if field.font_weight == "bold":
            qfont.setBold(True)
        if field.font_style == "italic":
            qfont.setItalic(True)
        self.setFont(qfont)
        self.setBrush(QBrush(QColor(field.color)))
        # Set position BEFORE enabling ItemSendsGeometryChanges so the initial
        # placement doesn't fire itemChange (which would round-trip the model).
        x = self._centered_x() if field.center_on_page_h else field.x_pct * page_w
        self.setPos(x, field.y_pct * page_h)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )

    def _centered_x(self) -> float:
        # boundingRect on QGraphicsSimpleTextItem returns the text's local rect
        # starting at (0, 0); width is the rendered text width in scene pixels.
        text_w = self.boundingRect().width()
        return (self._page_w - text_w) / 2

    def itemChange(self, change, value):  # type: ignore[override]
        if (
            change == QGraphicsItem.GraphicsItemChange.ItemPositionChange
            and self._field.center_on_page_h
            and isinstance(value, QPointF)
        ):
            # Pin x to the centered position; y can move freely.
            value = QPointF(self._centered_x(), value.y())
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            x_pct = self.pos().x() / self._page_w if self._page_w else 0.0
            y_pct = self.pos().y() / self._page_h if self._page_h else 0.0
            self._on_moved(self._index, x_pct, y_pct)
        return super().itemChange(change, value)
