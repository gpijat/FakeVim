#!/usr/bin/env python3
"""
FakeVim Python binding test / demo application.
Requires PySide6: pip install PySide6
"""
import sys
import os
import warnings

# Suppress the shiboken6/NumPy 1.x ↔ 2.x compatibility warning.
# This warning is harmless – shiboken6 imports fine – but looks like a fatal
# error in the terminal.  It appears when shiboken6 (compiled against NumPy
# 1.x) is loaded in an environment that also has NumPy 2.x installed.
warnings.filterwarnings("ignore", category=UserWarning, module="shiboken6")
warnings.filterwarnings("ignore", message=".*NumPy.*")

# On Windows, at least one PySide6 Qt sub-module must be imported *before*
# FakeVim so that Qt's DLLs are added to the DLL search path.  Importing
# `PySide6` alone is not sufficient.
from PySide6.QtCore import (QEvent, QRectF, Qt, QTimer, QRegularExpression)
from PySide6.QtGui import (QAbstractTextDocumentLayout, QColor, QFontMetrics, QPainter, QPalette, QTextCursor)
from PySide6.QtWidgets import (QApplication, QFileDialog, QLabel, QLineEdit,
                                QMainWindow, QMessageBox, QPlainTextEdit,
                                QStatusBar, QTextEdit)

from FakeVim import FakeVimHandler, FakeVimProxy, MessageLevel


def overrides(interface_class):
    """Decorator for overridden methods."""
    def overrider(method):
        assert method.__name__ in dir(interface_class), \
            f"{method.__name__} not in {interface_class}"
        return method
    return overrider


class Proxy(FakeVimProxy):
    """Used by FakeVim to modify or retrieve editor state."""

    def __init__(self, window, editor, handler):
        super().__init__(handler)
        self._handler = handler
        self._window = window
        self._editor = editor

        self._statusMessage = ""
        self._statusData = ""
        self._cursorPosition = -1
        self._cursorAnchor = -1
        self._eventFilter = None

        self._fileName = ""
        self._lastSavePath = ""

    def openFile(self, filePath):
        filePath = os.path.expanduser(filePath)
        try:
            if os.path.isfile(filePath):
                with open(filePath, 'r') as f:
                    self._fileName = filePath
                    self._editor.setPlainText(f.read())
            else:
                with open(filePath, 'w'):
                    self._fileName = filePath
        except Exception:
            self._handler.showMessage(
                MessageLevel.MessageError,
                f'Cannot open file "{filePath}"')

    def needSave(self):
        return self._editor.document().isModified()

    def maybeCloseEditor(self):
        if self.needSave():
            self._handler.showMessage(
                MessageLevel.MessageError,
                "No write since last change (add ! to override)")
            self._updateStatusBar()
            return False
        return True

    def commandQuit(self):
        QApplication.exit(0)

    def commandWrite(self, filePath=None):
        filePath = os.path.expanduser(filePath) if filePath else self._fileName

        if not filePath:
            filePath, _ = QFileDialog.getSaveFileName(
                self._window, "Save File ...", self._lastSavePath)
            if filePath:
                self._fileName = filePath
                self._lastSavePath = filePath

        if not filePath:
            return False

        try:
            with open(filePath, 'w') as f:
                buf = self._editor.toPlainText()
                f.write(buf)
                self._handler.showMessage(
                    MessageLevel.MessageInfo,
                    f'"{filePath}" {buf.count(chr(10))}L, {len(buf)}C written')
        except Exception:
            self._handler.showMessage(
                MessageLevel.MessageError,
                f'Failed to save file "{filePath}"')

        self._editor.document().setModified(False)
        return True

    @overrides(FakeVimProxy)
    def handleExCommand(self, cmd):
        if cmd.matches("e", "edit"):
            if cmd.hasBang or self.maybeCloseEditor():
                self.openFile(cmd.args)
        elif cmd.matches("q", "quit"):
            if cmd.hasBang or self.maybeCloseEditor():
                self.commandQuit()
        elif cmd.matches("w", "write"):
            self.commandWrite(cmd.args)
        elif cmd.cmd == "wq":
            self.commandWrite() and self.commandQuit()
        else:
            return False
        return True

    @overrides(FakeVimProxy)
    def enableBlockSelection(self, cursor):
        self._editor.setTextCursor(cursor)
        self._editor.setBlockSelection(True)

    @overrides(FakeVimProxy)
    def disableBlockSelection(self):
        self._editor.setBlockSelection(False)

    @overrides(FakeVimProxy)
    def blockSelection(self):
        self._editor.setBlockSelection(True)
        return self._editor.textCursor()

    @overrides(FakeVimProxy)
    def hasBlockSelection(self):
        return self._editor.hasBlockSelection()

    @overrides(FakeVimProxy)
    def commandBufferChanged(self, msg, cursorPosition, cursorAnchor,
                              messageLevel, eventFilter):
        self._cursorPosition = cursorPosition
        self._cursorAnchor = cursorAnchor
        self._statusMessage = msg
        self._updateStatusBar()
        self._eventFilter = eventFilter

    @overrides(FakeVimProxy)
    def statusDataChanged(self, msg):
        self._statusData = msg
        self._updateStatusBar()

    @overrides(FakeVimProxy)
    def extraInformationChanged(self, msg):
        QMessageBox.information(self._window, "Information", msg)

    @overrides(FakeVimProxy)
    def highlightMatches(self, pattern):
        self._editor.highlightMatches(pattern)

    def _updateStatusBar(self):
        self._window.statusBar().setStatus(
            self._statusMessage, self._statusData,
            self._cursorPosition, self._cursorAnchor, self._eventFilter)


class Editor(QTextEdit):
    """Editor widget driven by FakeVim."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._context = QAbstractTextDocumentLayout.PaintContext()
        self._lastCursorRect = None
        self._hasBlockSelection = False
        self._selection = []
        self._searchSelection = []

        self.viewport().installEventFilter(self)
        self.selectionChanged.connect(self._onSelectionChanged)
        self.cursorPositionChanged.connect(self._onSelectionChanged)

    def setBlockSelection(self, enabled):
        self._hasBlockSelection = enabled
        self._selection.clear()
        self._updateSelections()

    def hasBlockSelection(self):
        return self._hasBlockSelection

    def highlightMatches(self, pattern):
        cur = self.textCursor()
        re = QRegularExpression(pattern)
        cur = self.document().find(re)
        a = cur.position()

        self._searchSelection.clear()

        while not cur.isNull():
            if cur.hasSelection():
                sel = QAbstractTextDocumentLayout.Selection()
                sel.format.setBackground(QColor(Qt.yellow))
                sel.format.setForeground(QColor(Qt.black))
                sel.cursor = cur
                self._searchSelection.append(sel)
            else:
                cur.movePosition(QTextCursor.MoveOperation.NextCharacter)

            cur = self.document().find(re, cur)
            b = cur.position()
            if a == b:
                cur.movePosition(QTextCursor.MoveOperation.NextCharacter)
                cur = self.document().find(re, cur)
                b = cur.position()
                if a == b:
                    break
            a = b

        self._updateSelections()

    def eventFilter(self, viewport, event):
        """Handle paint event from text editor."""
        if viewport != self.viewport() or event.type() != QEvent.Type.Paint:
            return False

        tc = self.textCursor()
        self._context.cursorPosition = -1
        self._context.palette = self.palette()

        h = self._horizontalOffset()
        v = self._verticalOffset()
        self._context.clip = QRectF(event.rect().translated(h, v))

        painter = QPainter(viewport)
        painter.save()
        painter.translate(-h, -v)
        self._paintDocument(painter)

        if self.hasBlockSelection():
            rect = self.cursorRect(tc)
            tc2 = QTextCursor(tc)
            tc2.setPosition(tc.anchor())
            rect = rect.united(self.cursorRect(tc2))

            self._context.palette.setColor(
                QPalette.ColorRole.Base,
                self._context.palette.color(QPalette.ColorRole.Highlight))
            self._context.palette.setColor(
                QPalette.ColorRole.Text,
                self._context.palette.color(QPalette.ColorRole.HighlightedText))
            self._context.clip = QRectF(rect.translated(h, v))
            self._paintDocument(painter)

        painter.restore()

        rect = self.cursorRect()
        if self.overwriteMode() or self.hasBlockSelection():
            fm = QFontMetrics(self.font())
            c = self.document().characterAt(tc.position())
            w = fm.horizontalAdvance(c)
            rect.setWidth(w if w > 0 else fm.averageCharWidth())
        else:
            rect.setWidth(2)
            rect.adjust(-1, 0, 0, 0)

        if self.hasBlockSelection():
            startCol = self._columnForPosition(tc.anchor())
            endCol = self._columnForPosition(tc.position())
            if startCol < endCol:
                rect.moveLeft(rect.left() - rect.width())

        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Difference)
        painter.fillRect(rect, QColor("white"))

        if (not self.hasBlockSelection() and
                self._lastCursorRect is not None and
                self._lastCursorRect.width() != rect.width()):
            viewport.update()

        self._lastCursorRect = rect
        return True

    def _columnForPosition(self, position):
        return position - self.document().findBlock(position).position()

    def _paintDocument(self, painter):
        painter.setClipRect(self._context.clip)
        painter.fillRect(self._context.clip, self._context.palette.base())
        self.document().documentLayout().draw(painter, self._context)

    def _horizontalOffset(self):
        hbar = self.horizontalScrollBar()
        return hbar.maximum() - hbar.value() if self.isRightToLeft() else hbar.value()

    def _verticalOffset(self):
        return self.verticalScrollBar().value()

    def _updateSelections(self):
        self._context.selections = self._searchSelection + self._selection
        self.viewport().update()

    def _onSelectionChanged(self):
        self._hasBlockSelection = False
        self._selection.clear()

        sel = QAbstractTextDocumentLayout.Selection()
        sel.cursor = self.textCursor()
        if sel.cursor.hasSelection():
            pal = self.palette()
            sel.format.setBackground(pal.color(QPalette.ColorRole.Highlight))
            sel.format.setForeground(pal.color(QPalette.ColorRole.HighlightedText))
            self._selection.append(sel)

        self._updateSelections()


class StatusBar(QStatusBar):
    def __init__(self, window):
        super().__init__(window)
        self._statusMessageLabel = QLabel(self)
        self._statusDataLabel = QLabel(self)
        self._commandLine = QLineEdit(self)

        self.addPermanentWidget(self._statusMessageLabel, 1)
        self.addPermanentWidget(self._commandLine, 1)
        self.addPermanentWidget(self._statusDataLabel)

        self._commandLine.hide()
        window.setStatusBar(self)

    def setStatus(self, statusMessage, statusData, cursorPosition,
                   cursorAnchor, eventFilter):
        commandMode = cursorPosition != -1
        self._commandLine.setVisible(commandMode)
        self._statusMessageLabel.setVisible(not commandMode)

        if commandMode:
            self._commandLine.installEventFilter(eventFilter)
            self._commandLine.setFocus()
            self._commandLine.setText(statusMessage)
            self._commandLine.setSelection(
                cursorPosition, cursorAnchor - cursorPosition)
        else:
            self._statusMessageLabel.setText(statusMessage)

        self._statusDataLabel.setText(statusData)


class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._editor = Editor(self)
        font = self._editor.font()
        font.setFamily("Monospace")
        self._editor.setFont(font)
        self.setCentralWidget(self._editor)
        self.move(0, 0)
        self.resize(600, 600)

        self._statusBar = StatusBar(self)
        self._handler = FakeVimHandler(self._editor)
        self._proxy = Proxy(self, self._editor, self._handler)

        self._handler.installEventFilter()
        self._handler.setupWidget()
        self._handler.handleCommand(
            'source {}'.format(os.path.expanduser("~/.vimrc")))

    def command(self, cmd):
        self._handler.handleCommand(cmd)

    def openFile(self, filePath):
        self._proxy.openFile(filePath)

    def closeEvent(self, event):
        event.ignore()
        if self._proxy.maybeCloseEditor():
            self._proxy.commandQuit()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = MainWindow()
    if len(sys.argv) > 1:
        window.openFile(sys.argv[1])
    window.show()

    cmd = os.environ.get("FAKEVIM_CMD")
    if cmd:
        QTimer.singleShot(0, lambda: window.command(cmd))

    sys.exit(app.exec())
