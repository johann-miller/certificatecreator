"""Interactive line for the canvas.

Body drag moves both endpoints together. When selected, two handles at the
endpoints let the user reshape the line. Endpoints are stored in local coords
relative to the item's pos; pos is the midpoint of the line.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Optional

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QCursor, QPainter, QPen
from PyQt6.QtWidgets import (
    QGraphicsItem,
    QGraphicsObject,
    QGraphicsSceneHoverEvent,
    QGraphicsSceneMouseEvent,
    QStyleOptionGraphicsItem,
    QWidget,
)


HANDLE_SIZE = 10.0
HIT_PADDING = 4.0


class _Endpoint(IntEnum):
    NONE = -1
    P1 = 0
    P2 = 1


@dataclass
class _DragState:
    endpoint: _Endpoint


class LineItem(QGraphicsObject):
    """Line with two draggable endpoint handles."""

    geometryChanged = pyqtSignal()

    def __init__(
        self,
        p1_scene: QPointF,
        p2_scene: QPointF,
        thickness: float,
        color: str,
        center_on_page_h: bool = False,
        page_w: float = 0.0,
    ) -> None:
        super().__init__()
        self._center_h = bool(center_on_page_h)
        self._page_w = float(page_w)
        self._thickness = float(thickness)
        self._color = color
        self._drag: Optional[_DragState] = None

        if self._center_h and self._page_w > 0:
            # Force centering: pos.x sits at page center; locals mirror around 0.
            length_x = p2_scene.x() - p1_scene.x()  # signed, preserves left/right
            mid_y = (p1_scene.y() + p2_scene.y()) / 2
            self.setPos(QPointF(self._page_w / 2, mid_y))
            self._p1_local = QPointF(-length_x / 2, p1_scene.y() - mid_y)
            self._p2_local = QPointF(length_x / 2, p2_scene.y() - mid_y)
        else:
            mid = QPointF((p1_scene.x() + p2_scene.x()) / 2, (p1_scene.y() + p2_scene.y()) / 2)
            self.setPos(mid)
            self._p1_local = p1_scene - mid
            self._p2_local = p2_scene - mid

        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges
        )
        self.setAcceptHoverEvents(True)
        self.setZValue(0.5)  # above reference image, below field text

    # ---------- accessors ----------

    def endpoints_scene(self) -> tuple[QPointF, QPointF]:
        return self.mapToScene(self._p1_local), self.mapToScene(self._p2_local)

    def set_geometry(self, p1_scene: QPointF, p2_scene: QPointF, thickness: float, color: str) -> None:
        self.prepareGeometryChange()
        mid = QPointF((p1_scene.x() + p2_scene.x()) / 2, (p1_scene.y() + p2_scene.y()) / 2)
        self.setPos(mid)
        self._p1_local = p1_scene - mid
        self._p2_local = p2_scene - mid
        self._thickness = float(thickness)
        self._color = color
        self.update()

    # ---------- QGraphicsItem overrides ----------

    def boundingRect(self) -> QRectF:
        pad = HANDLE_SIZE + self._thickness + HIT_PADDING
        rect = QRectF(self._p1_local, self._p2_local).normalized()
        return rect.adjusted(-pad, -pad, pad, pad)

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        painter.setPen(QPen(QColor(self._color), self._thickness))
        painter.drawLine(self._p1_local, self._p2_local)
        if not self.isSelected():
            return
        painter.setPen(QPen(QColor("#3399ff"), 1.2))
        painter.setBrush(QBrush(QColor("white")))
        for p in (self._p1_local, self._p2_local):
            painter.drawRect(
                QRectF(p.x() - HANDLE_SIZE / 2, p.y() - HANDLE_SIZE / 2, HANDLE_SIZE, HANDLE_SIZE)
            )

    def shape(self):  # type: ignore[override]
        # Make the line easier to click: include endpoint handles and a thick
        # corridor around the line itself.
        from PyQt6.QtGui import QPainterPath, QPainterPathStroker
        path = QPainterPath()
        path.moveTo(self._p1_local)
        path.lineTo(self._p2_local)
        stroker = QPainterPathStroker()
        stroker.setWidth(max(self._thickness, 1.0) + 2 * HIT_PADDING)
        line_shape = stroker.createStroke(path)
        for p in (self._p1_local, self._p2_local):
            line_shape.addRect(
                QRectF(p.x() - HANDLE_SIZE / 2, p.y() - HANDLE_SIZE / 2, HANDLE_SIZE, HANDLE_SIZE)
            )
        return line_shape

    # ---------- mouse events ----------

    def _endpoint_at(self, local_pos: QPointF) -> _Endpoint:
        for ep, p in ((_Endpoint.P1, self._p1_local), (_Endpoint.P2, self._p2_local)):
            r = QRectF(p.x() - HANDLE_SIZE / 2, p.y() - HANDLE_SIZE / 2, HANDLE_SIZE, HANDLE_SIZE)
            if r.contains(local_pos):
                return ep
        return _Endpoint.NONE

    def hoverMoveEvent(self, event: QGraphicsSceneHoverEvent) -> None:
        if self.isSelected() and self._endpoint_at(event.pos()) != _Endpoint.NONE:
            self.setCursor(QCursor(Qt.CursorShape.SizeAllCursor))
        else:
            self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))
        super().hoverMoveEvent(event)

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if self.isSelected():
            ep = self._endpoint_at(event.pos())
            if ep != _Endpoint.NONE:
                self._drag = _DragState(endpoint=ep)
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if self._drag is None:
            super().mouseMoveEvent(event)
            self.geometryChanged.emit()
            return
        new_local = self.mapFromScene(event.scenePos())
        self.prepareGeometryChange()
        if self._drag.endpoint == _Endpoint.P1:
            self._p1_local = new_local
            if self._center_h:
                # Mirror the other endpoint's x around the local origin so the
                # line stays horizontally centered around pos (= page center).
                self._p2_local = QPointF(-new_local.x(), self._p2_local.y())
        else:
            self._p2_local = new_local
            if self._center_h:
                self._p1_local = QPointF(-new_local.x(), self._p1_local.y())
        self.update()
        self.geometryChanged.emit()
        event.accept()

    def itemChange(self, change, value):  # type: ignore[override]
        if (
            change == QGraphicsItem.GraphicsItemChange.ItemPositionChange
            and self._center_h
            and self._page_w > 0
            and isinstance(value, QPointF)
        ):
            # Body drag: lock x to the page center.
            value = QPointF(self._page_w / 2, value.y())
        return super().itemChange(change, value)

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        self._drag = None
        super().mouseReleaseEvent(event)
        self.geometryChanged.emit()
