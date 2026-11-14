"""Time ruler, sequential video lane and independent audio lanes."""
import math
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget


class Timeline(QWidget):
    selected = Signal(str, int)
    seeked = Signal(float)
    audio_moved = Signal(int, float)
    video_moved = Signal(int, int)
    margin = 100
    ruler = 28
    lane = 42

    def __init__(self):
        super().__init__()
        self.project = None
        self.pixels_per_second = 50
        self.position = 0
        self.selection = ('video', -1)
        self.drag = None
        self.setToolTip('Click ruler to seek. Drag video clips to reorder; drag audio horizontally to move. Ctrl+B splits at the playhead.')

    def set_project(self, project, selection):
        self.project = project
        self.selection = selection
        self.position = min(self.position, project.duration)
        self.resize_content()

    def resize_content(self):
        duration = self.project.duration if self.project else 0
        self.setFixedSize(min(16_000_000, max(700, math.ceil(duration*self.pixels_per_second)+self.margin+60)), self.ruler+self.lane*(1+len(self.project.audio_clips) if self.project else 1)+8)
        self.update()

    def set_zoom(self, value):
        self.pixels_per_second = value
        self.resize_content()

    def set_position(self, value):
        self.position = value
        self.update()

    def seconds(self, x):
        return max(0, (x-self.margin)/self.pixels_per_second)

    def rectangles(self):
        if not self.project:
            return
        at = 0
        for i, clip in enumerate(self.project.clips):
            yield 'video', i, QRectF(self.margin+at*self.pixels_per_second, self.ruler+3, max(2, clip.duration*self.pixels_per_second-2), self.lane-6)
            at += clip.duration
        for i, clip in enumerate(self.project.audio_clips):
            yield 'audio', i, QRectF(self.margin+clip.at*self.pixels_per_second, self.ruler+(i+1)*self.lane+3, max(2, clip.duration*self.pixels_per_second-2), self.lane-6)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor('#101722'))
        painter.setPen(QColor('#b6c6da'))
        painter.drawText(8, self.ruler+25, 'VIDEO')
        if not self.project:
            return
        for i in range(len(self.project.audio_clips)):
            painter.drawText(8, self.ruler+(i+1)*self.lane+25, f'AUDIO {i+1}')
        step = next((s for s in (.1,.2,.5,1,2,5,10,30,60,120,300,600,1800,3600) if s*self.pixels_per_second >= 65), 3600)
        first = max(0, math.floor(self.seconds(event.rect().left())/step))
        last = math.ceil(self.seconds(event.rect().right())/step)
        for tick in range(first,last+1):
            value = tick*step
            x = int(self.margin+value*self.pixels_per_second)
            painter.setPen(QColor('#29374a'))
            painter.drawLine(x,self.ruler,x,self.height())
            painter.setPen(QColor('#b6c6da'))
            painter.drawText(x+3,18,f'{value:g}s')
        for kind, index, rect in self.rectangles():
            if not rect.intersects(QRectF(event.rect())):
                continue
            color = '#326a9c' if kind == 'video' else '#216f65'
            painter.setBrush(QColor(color))
            painter.setPen(QPen(QColor('#ffc66d' if self.selection==(kind,index) else color),2))
            painter.drawRoundedRect(rect,4,4)
            clip = (self.project.clips if kind=='video' else self.project.audio_clips)[index]
            painter.save()
            painter.setClipRect(rect.adjusted(4,0,-4,0))
            painter.setPen(QColor('white'))
            painter.drawText(rect.adjusted(6,0,-4,0),Qt.AlignmentFlag.AlignVCenter,Path(clip.path).name)
            painter.restore()
        x = int(self.margin+self.position*self.pixels_per_second)
        painter.setPen(QPen(QColor('#ffcb70'),2))
        painter.drawLine(x,0,x,self.height())

    def mousePressEvent(self, event):
        if event.button()!=Qt.MouseButton.LeftButton or not self.project:
            return
        point = event.position()
        if point.y() >= self.ruler:
            for kind,index,rect in self.rectangles():
                if rect.contains(point):
                    self.selection = (kind,index)
                    self.selected.emit(kind,index)
                    self.drag = (kind,index,point.x(),self.project.audio_clips[index].at if kind=='audio' else 0)
                    self.update()
                    return
        self.seeked.emit(min(self.project.duration,self.seconds(point.x())))

    def mouseReleaseEvent(self, event):
        if not self.drag:
            return
        kind,index,x,at = self.drag
        self.drag = None
        delta = event.position().x()-x
        if abs(delta) < 5:
            return
        if kind=='audio':
            value = max(0,min(86400,round((at+delta/self.pixels_per_second)*self.project.fps)/self.project.fps))
            self.audio_moved.emit(index,value)
        else:
            at = self.seconds(event.position().x())
            cursor = 0
            insertion = len(self.project.clips)
            for n, clip in enumerate(self.project.clips):
                if at < cursor+clip.duration/2:
                    insertion = n
                    break
                cursor += clip.duration
            destination = insertion-1 if insertion>index else insertion
            if destination!=index:
                self.video_moved.emit(index,destination)
