"""Interactive QGraphicsObject for the reference image.

Move: drag the image body.
Resize: 8 handles (4 corners, 4 edges). Corners aspect-lock when configured.
Rotate: handle above the top edge.

The item uses center-anchored local coords (rect from -w/2 to +w/2). Position
represents the scene location of the image's center. setTransformOriginPoint
is therefore (0, 0) — rotation pivots around the center naturally.

Resizing anchors the opposite handle's scene position so dragging feels
correct at any rotation. Aspect lock applies on corner handles only.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import IntEnum
from typing import Optional

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QCursor, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QGraphicsItem,
    QGraphicsObject,
    QGraphicsSceneHoverEvent,
    QGraphicsSceneMouseEvent,
    QStyleOptionGraphicsItem,
    QWidget,
)


HANDLE_SIZE = 10.0
ROTATION_HANDLE_OFFSET = 28.0
MIN_DIM = 8.0
SNAP_ANGLE_DEG = 15.0


class Handle(IntEnum):
    NONE = -1
    TOP_LEFT = 0
    TOP = 1
    TOP_RIGHT = 2
    RIGHT = 3
    BOTTOM_RIGHT = 4
    BOTTOM = 5
    BOTTOM_LEFT = 6
    LEFT = 7
    ROTATE = 8


CORNER_HANDLES = {Handle.TOP_LEFT, Handle.TOP_RIGHT, Handle.BOTTOM_RIGHT, Handle.BOTTOM_LEFT}
EDGE_HANDLES = {Handle.TOP, Handle.RIGHT, Handle.BOTTOM, Handle.LEFT}


@dataclass
class _DragState:
    handle: Handle
    w0: float
    h0: float
    anchor_scene: QPointF
    rotation0: float
    press_scene: QPointF


def _rotate(p: QPointF, angle_deg: float) -> QPointF:
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    return QPointF(p.x() * c - p.y() * s, p.x() * s + p.y() * c)


class ReferenceImageItem(QGraphicsObject):
    """Reference image with move/resize/rotate handles.

    Emits ``geometryChanged`` whenever the user manipulates the item.
    Geometry is exposed as (center_x, center_y, width, height, rotation_deg)
    in *scene* (canvas pixel) coordinates — the caller maps back to
    percentages of the page.
    """

    geometryChanged = pyqtSignal()

    def __init__(self, pixmap: QPixmap, width: float, height: float) -> None:
        super().__init__()
        self._pixmap = pixmap
        self._w = float(width)
        self._h = float(height)
        self._lock_aspect = True
        self._drag: Optional[_DragState] = None

        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges
        )
        self.setAcceptHoverEvents(True)
        # Reference is below the field layer.
        self.setZValue(0)

    # ---------- geometry accessors ----------

    def image_width(self) -> float:
        return self._w

    def image_height(self) -> float:
        return self._h

    def set_lock_aspect(self, lock: bool) -> None:
        self._lock_aspect = lock

    def set_geometry(
        self,
        center: QPointF,
        width: float,
        height: float,
        rotation_deg: float,
    ) -> None:
        """Programmatic update (e.g., from the numeric panel)."""
        self.prepareGeometryChange()
        self._w = max(MIN_DIM, float(width))
        self._h = max(MIN_DIM, float(height))
        self.setPos(center)
        self.setRotation(rotation_deg)
        self.update()

    # ---------- QGraphicsItem overrides ----------

    def boundingRect(self) -> QRectF:
        pad = HANDLE_SIZE + ROTATION_HANDLE_OFFSET
        return QRectF(
            -self._w / 2 - pad,
            -self._h / 2 - pad,
            self._w + 2 * pad,
            self._h + 2 * pad,
        )

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        rect = QRectF(-self._w / 2, -self._h / 2, self._w, self._h)
        painter.drawPixmap(rect, self._pixmap, QRectF(self._pixmap.rect()))
        if not self.isSelected():
            return
        # Selection rect.
        painter.setPen(QPen(QColor("#3399ff"), 1.2, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(rect)
        # Rotation handle stem.
        top_mid = QPointF(0, -self._h / 2)
        rot_pos = QPointF(0, -self._h / 2 - ROTATION_HANDLE_OFFSET)
        painter.setPen(QPen(QColor("#3399ff"), 1.2))
        painter.drawLine(top_mid, rot_pos)
        # Handles.
        painter.setBrush(QBrush(QColor("white")))
        painter.setPen(QPen(QColor("#3399ff"), 1.2))
        for h, p in self._handle_points().items():
            if h == Handle.ROTATE:
                painter.drawEllipse(p, HANDLE_SIZE / 2, HANDLE_SIZE / 2)
            else:
                painter.drawRect(
                    QRectF(
                        p.x() - HANDLE_SIZE / 2,
                        p.y() - HANDLE_SIZE / 2,
                        HANDLE_SIZE,
                        HANDLE_SIZE,
                    )
                )

    # ---------- handle geometry ----------

    def _handle_points(self) -> dict[Handle, QPointF]:
        w2, h2 = self._w / 2, self._h / 2
        return {
            Handle.TOP_LEFT: QPointF(-w2, -h2),
            Handle.TOP: QPointF(0, -h2),
            Handle.TOP_RIGHT: QPointF(w2, -h2),
            Handle.RIGHT: QPointF(w2, 0),
            Handle.BOTTOM_RIGHT: QPointF(w2, h2),
            Handle.BOTTOM: QPointF(0, h2),
            Handle.BOTTOM_LEFT: QPointF(-w2, h2),
            Handle.LEFT: QPointF(-w2, 0),
            Handle.ROTATE: QPointF(0, -h2 - ROTATION_HANDLE_OFFSET),
        }

    def _handle_at(self, local_pos: QPointF) -> Handle:
        """Return which handle (if any) contains the local point."""
        for handle, p in self._handle_points().items():
            r = QRectF(
                p.x() - HANDLE_SIZE / 2,
                p.y() - HANDLE_SIZE / 2,
                HANDLE_SIZE,
                HANDLE_SIZE,
            )
            if r.contains(local_pos):
                return handle
        return Handle.NONE

    def _anchor_local(self, handle: Handle) -> QPointF:
        """Local position (in current size) of the handle opposite to `handle`."""
        opposites = {
            Handle.TOP_LEFT: Handle.BOTTOM_RIGHT,
            Handle.TOP: Handle.BOTTOM,
            Handle.TOP_RIGHT: Handle.BOTTOM_LEFT,
            Handle.RIGHT: Handle.LEFT,
            Handle.BOTTOM_RIGHT: Handle.TOP_LEFT,
            Handle.BOTTOM: Handle.TOP,
            Handle.BOTTOM_LEFT: Handle.TOP_RIGHT,
            Handle.LEFT: Handle.RIGHT,
        }
        return self._handle_points()[opposites[handle]]

    # ---------- mouse events ----------

    def hoverMoveEvent(self, event: QGraphicsSceneHoverEvent) -> None:
        if self.isSelected():
            handle = self._handle_at(event.pos())
            self.setCursor(_cursor_for(handle))
        else:
            self.setCursor(QCursor(Qt.CursorShape.SizeAllCursor))
        super().hoverMoveEvent(event)

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        handle = self._handle_at(event.pos()) if self.isSelected() else Handle.NONE
        if handle != Handle.NONE:
            anchor_scene: QPointF
            if handle == Handle.ROTATE:
                anchor_scene = self.scenePos()  # rotation pivot = item center
            else:
                anchor_scene = self.mapToScene(self._anchor_local(handle))
            self._drag = _DragState(
                handle=handle,
                w0=self._w,
                h0=self._h,
                anchor_scene=anchor_scene,
                rotation0=self.rotation(),
                press_scene=event.scenePos(),
            )
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if self._drag is None:
            super().mouseMoveEvent(event)
            self.geometryChanged.emit()  # plain move
            return
        if self._drag.handle == Handle.ROTATE:
            self._apply_rotation(event)
        else:
            self._apply_resize(event)
        self.geometryChanged.emit()
        event.accept()

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        self._drag = None
        super().mouseReleaseEvent(event)
        self.geometryChanged.emit()

    # ---------- transform helpers ----------

    def _apply_rotation(self, event: QGraphicsSceneMouseEvent) -> None:
        center = self.scenePos()
        delta = event.scenePos() - center
        angle = math.degrees(math.atan2(delta.y(), delta.x())) + 90.0
        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            angle = round(angle / SNAP_ANGLE_DEG) * SNAP_ANGLE_DEG
        self.prepareGeometryChange()
        self.setRotation(angle)
        self.update()

    def _apply_resize(self, event: QGraphicsSceneMouseEvent) -> None:
        assert self._drag is not None
        drag = self._drag
        # Mouse delta in scene → in local (unrotated) frame.
        delta_scene = event.scenePos() - drag.press_scene
        local_delta = _rotate(delta_scene, -drag.rotation0)

        sx, sy = _resize_signs(drag.handle)
        new_w = max(MIN_DIM, drag.w0 + sx * local_delta.x())
        new_h = max(MIN_DIM, drag.h0 + sy * local_delta.y())

        force_aspect = (
            drag.handle in CORNER_HANDLES
            and (self._lock_aspect or bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier))
        )
        if force_aspect and drag.h0 > 0 and drag.w0 > 0:
            ratio = drag.w0 / drag.h0
            if new_w / new_h > ratio:
                new_w = new_h * ratio
            else:
                new_h = new_w / ratio

        if drag.handle in EDGE_HANDLES:
            # Edge handles only change one dimension.
            if drag.handle in (Handle.TOP, Handle.BOTTOM):
                new_w = drag.w0
            else:
                new_h = drag.h0

        # Recompute position so anchor's scene point stays fixed.
        # Anchor's local position is the opposite handle's local pos at the NEW size.
        self.prepareGeometryChange()
        self._w = new_w
        self._h = new_h
        anchor_local_new = self._anchor_local(drag.handle)
        rotated = _rotate(anchor_local_new, drag.rotation0)
        new_pos = drag.anchor_scene - rotated
        self.setPos(new_pos)
        self.update()


def _resize_signs(handle: Handle) -> tuple[float, float]:
    """Per-handle multipliers applied to local (dx, dy) mouse delta."""
    return {
        Handle.TOP_LEFT: (-1.0, -1.0),
        Handle.TOP: (0.0, -1.0),
        Handle.TOP_RIGHT: (1.0, -1.0),
        Handle.RIGHT: (1.0, 0.0),
        Handle.BOTTOM_RIGHT: (1.0, 1.0),
        Handle.BOTTOM: (0.0, 1.0),
        Handle.BOTTOM_LEFT: (-1.0, 1.0),
        Handle.LEFT: (-1.0, 0.0),
    }[handle]


def _cursor_for(handle: Handle) -> QCursor:
    mapping = {
        Handle.TOP_LEFT: Qt.CursorShape.SizeFDiagCursor,
        Handle.BOTTOM_RIGHT: Qt.CursorShape.SizeFDiagCursor,
        Handle.TOP_RIGHT: Qt.CursorShape.SizeBDiagCursor,
        Handle.BOTTOM_LEFT: Qt.CursorShape.SizeBDiagCursor,
        Handle.TOP: Qt.CursorShape.SizeVerCursor,
        Handle.BOTTOM: Qt.CursorShape.SizeVerCursor,
        Handle.LEFT: Qt.CursorShape.SizeHorCursor,
        Handle.RIGHT: Qt.CursorShape.SizeHorCursor,
        Handle.ROTATE: Qt.CursorShape.CrossCursor,
    }
    return QCursor(mapping.get(handle, Qt.CursorShape.SizeAllCursor))
