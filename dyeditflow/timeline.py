"""Time ruler, sequential video lane and independent audio lanes."""
import math
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget
from .engine import is_image


class Timeline(QWidget):
    selected = Signal(str, int)
    seeked = Signal(float)
    audio_moved = Signal(int, float)
    video_moved = Signal(int, int)
    text_moved = Signal(int,float)
    files_dropped = Signal(list, float)
    range_changed = Signal(float, float)
    range_finished = Signal()
    image_resized = Signal(int, float)
    margin = 100
    ruler = 28
    lane = 42

    def __init__(self):
        super().__init__()
        self.project = None
        self.pixels_per_second = 50
        self.position = 0
        self.selection = ('video', -1)
        self.resizing = None
        self.drag = None
        self.scrubbing = False
        self.last_scrub = None
        self.select_range=False
        self.selection_range=None
        self.range_anchor=None
        self.range_scope='project'
        self.range_index=-1
        self.range_limits=(0,0)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip('Click ruler to seek. Drag video clips to reorder; drag audio horizontally to move. Ctrl+B splits at the playhead.')

    def set_project(self, project, selection):
        self.project = project
        self.selection = selection
        self.position = min(self.position, project.duration)
        self.resize_content()

    def resize_content(self):
        duration = self.project.duration if self.project else 0
        if self.resizing:
            duration = max(duration, self.project.video_duration + self.resizing[3] - self.resizing[2])
        self.setFixedSize(min(16_000_000, max(700, math.ceil(duration*self.pixels_per_second)+self.margin+60)), self.ruler+self.lane*(1+max(1,len(self.project.audio_clips))+len(self.project.text_clips) if self.project else 2)+8)
        self.update()

    def set_zoom(self, value):
        self.pixels_per_second = value
        self.resize_content()

    def set_position(self, value):
        self.position = value
        self.update()

    def seconds(self, x):
        return max(0, (x-self.margin)/self.pixels_per_second)

    def set_range(self, start, end):
        self.selection_range=(start,end) if end>start else None
        self.update()

    def drag_range(self,x):
        lower,upper=self.range_limits if self.range_scope!='project' else (0,self.project.video_duration)
        value=min(upper,max(lower,self.seconds(x)))
        start,end=sorted((self.range_anchor,value))
        self.selection_range=(start,end)
        self.range_changed.emit(start,end)
        self.update()

    def rectangles(self):
        if not self.project:
            return
        at = 0
        for i, clip in enumerate(self.project.clips):
            duration = self.resizing[3] if self.resizing and self.resizing[0]==i else clip.duration
            yield 'video', i, QRectF(self.margin+at*self.pixels_per_second, self.ruler+3, max(2, duration*self.pixels_per_second-2), self.lane-6)
            at += duration
        for i, clip in enumerate(self.project.audio_clips):
            yield 'audio', i, QRectF(self.margin+clip.at*self.pixels_per_second, self.ruler+(i+1)*self.lane+3, max(2, clip.duration*self.pixels_per_second-2), self.lane-6)
        for i, clip in enumerate(self.project.text_clips):
            lane=1+max(1,len(self.project.audio_clips))+i
            yield 'text',i,QRectF(self.margin+clip.at*self.pixels_per_second,self.ruler+lane*self.lane+3,max(2,clip.duration*self.pixels_per_second-2),self.lane-6)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor('#101722'))
        painter.setPen(QColor('#b6c6da'))
        painter.drawText(8, self.ruler+25, 'VIDEO')
        if not self.project:
            return
        for i in range(len(self.project.audio_clips)):
            painter.drawText(8, self.ruler+(i+1)*self.lane+25, f'AUDIO {i+1}')
        if not self.project.audio_clips:
            painter.drawText(8,self.ruler+self.lane+25,'AUDIO')
        for i in range(len(self.project.text_clips)):
            painter.drawText(8,self.ruler+(1+max(1,len(self.project.audio_clips))+i)*self.lane+25,f'TEXT {i+1}')
        step = next((s for s in (1/self.project.fps,.05,.1,.2,.5,1,2,5,10,30,60,120,300,600,1800,3600) if s*self.pixels_per_second >= 65), 3600)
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
            color = {'video':'#326a9c','audio':'#216f65','text':'#70559d'}[kind]
            painter.setBrush(QColor(color))
            painter.setPen(QPen(QColor('#ffc66d' if self.selection==(kind,index) else color),2))
            painter.drawRoundedRect(rect,4,4)
            clip = {'video':self.project.clips,'audio':self.project.audio_clips,'text':self.project.text_clips}[kind][index]
            painter.save()
            painter.setClipRect(rect.adjusted(4,0,-4,0))
            painter.setPen(QColor('white'))
            label=clip.text if kind=='text' else ('[M] ' if clip.muted else '')+Path(clip.path).name
            painter.drawText(rect.adjusted(6,0,-4,0),Qt.AlignmentFlag.AlignVCenter,label)
            painter.restore()
            if kind=='video' and is_image(clip.path):
                painter.setPen(QPen(QColor('#f5d48e'),2))
                edge=int(rect.right()-3)
                painter.drawLine(edge,int(rect.top()+8),edge,int(rect.bottom()-8))
        if self.resizing:
            index,_,_,duration=self.resizing
            painter.setPen(QColor('#f5d48e'))
            painter.drawText(event.rect().left()+self.margin,18,f'{round(duration*self.project.fps)} frames / {duration:.3f}s')
        x = int(self.margin+self.position*self.pixels_per_second)
        if self.selection_range:
            start,end=self.selection_range
            left=self.margin+start*self.pixels_per_second
            right=self.margin+end*self.pixels_per_second
            top,bottom=0,self.height()
            if self.range_scope=='video':
                top,bottom=self.ruler,self.ruler+self.lane
            elif self.range_scope=='audio':
                top=self.ruler+(self.range_index+1)*self.lane
                bottom=top+self.lane
            painter.fillRect(QRectF(left,top,right-left,bottom-top),QColor(66,196,194,55))
            painter.setPen(QPen(QColor('#45e0d0'),3))
            for edge in (left,right):
                painter.drawLine(int(edge),top,int(edge),bottom)
                painter.fillRect(QRectF(edge-4,0,8,12),QColor('#45e0d0'))
        painter.setPen(QPen(QColor('#ffcb70'),2))
        painter.drawLine(x,0,x,self.height())

    def mousePressEvent(self, event):
        if event.button()!=Qt.MouseButton.LeftButton or not self.project:
            return
        self.setFocus(Qt.FocusReason.MouseFocusReason)
        point = event.position()
        if self.selection_range and point.y()<=self.ruler:
            start,end=self.selection_range
            for edge,anchor in ((start,end),(end,start)):
                if abs(point.x()-(self.margin+edge*self.pixels_per_second))<=6:
                    self.range_anchor=anchor
                    return
        if self.select_range:
            for kind,index,rect in self.rectangles():
                if rect.contains(point) and kind in ('audio','video'):
                    self.selected.emit(kind,index)
                    break
            lower,upper=self.range_limits if self.range_scope!='project' else (0,self.project.video_duration)
            self.range_anchor=min(upper,max(lower,self.seconds(point.x())))
            self.drag_range(point.x())
            return
        edge=self.image_edge(point)
        if edge is not None:
            clip=self.project.clips[edge]
            self.selection=('video',edge)
            self.selected.emit('video',edge)
            self.resizing=(edge,point.x(),clip.duration,clip.duration)
            self.setCursor(Qt.CursorShape.SizeHorCursor)
            return
        if abs(point.x()-(self.margin+self.position*self.pixels_per_second))<=7:
            self.scrubbing=True
            self.last_scrub=None
            self.scrub_to(point.x())
            return
        if point.y() >= self.ruler:
            for kind,index,rect in self.rectangles():
                if rect.contains(point):
                    self.selection = (kind,index)
                    self.selected.emit(kind,index)
                    at=({'audio':self.project.audio_clips,'text':self.project.text_clips}[kind][index].at if kind!='video' else 0)
                    self.drag = (kind,index,point.x(),at)
                    self.update()
                    return
        self.scrubbing = True
        self.last_scrub=None
        self.scrub_to(point.x())

    def scrub_to(self, x):
        value=min(self.project.duration,self.seconds(x))
        if value!=self.last_scrub:
            self.last_scrub=value
            self.seeked.emit(value)

    def image_edge(self, point):
        if not self.project or self.select_range:
            return None
        for kind,index,rect in self.rectangles():
            if kind=='video' and is_image(self.project.clips[index].path) and rect.top()<=point.y()<=rect.bottom() and abs(point.x()-rect.right())<=5:
                return index
        return None

    def resize_image_to(self, x):
        index,origin,original,_=self.resizing
        clip=self.project.clips[index]
        frames=max(1, min(math.floor((86400-clip.start)*self.project.fps), round((original+(x-origin)/self.pixels_per_second)*self.project.fps)))
        duration=frames/self.project.fps
        self.resizing=(index,origin,original,duration)
        self.setToolTip(f'{frames} frames / {duration:.3f} s — release to apply; Esc to cancel')
        self.resize_content()

    def keyPressEvent(self, event):
        if event.key()==Qt.Key.Key_Escape and self.resizing:
            self.resizing=None
            self.resize_content()
            self.unsetCursor()
            event.accept()
            return
        super().keyPressEvent(event)

    def mouseMoveEvent(self, event):
        if self.resizing:
            self.resize_image_to(event.position().x())
        elif self.range_anchor is not None:
            self.drag_range(event.position().x())
        elif self.scrubbing and self.project:
            self.scrub_to(event.position().x())
        else:
            near=self.image_edge(event.position()) is not None or abs(event.position().x()-(self.margin+self.position*self.pixels_per_second))<=7
            self.setCursor(Qt.CursorShape.SizeHorCursor if near else Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self, event):
        if event.button()!=Qt.MouseButton.LeftButton:
            return
        if self.resizing:
            self.resize_image_to(event.position().x())
            index,_,original,duration=self.resizing
            self.resizing=None
            self.resize_content()
            self.unsetCursor()
            if abs(duration-original)>1e-8:
                self.image_resized.emit(index,duration)
            return
        if self.range_anchor is not None:
            self.drag_range(event.position().x())
            self.range_anchor=None
            self.range_finished.emit()
            return
        if self.scrubbing:
            self.scrubbing = False
            self.scrub_to(event.position().x())
            return
        if not self.drag:
            return
        kind,index,x,at = self.drag
        self.drag = None
        delta = event.position().x()-x
        if abs(delta) < 5:
            self.seeked.emit(min(self.project.duration,self.seconds(event.position().x())))
            return
        if kind in ('audio','text'):
            value = max(0,min(86400,round((at+delta/self.pixels_per_second)*self.project.fps)/self.project.fps))
            (self.audio_moved if kind=='audio' else self.text_moved).emit(index,value)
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

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() and any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths=[url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        if paths:
            self.files_dropped.emit(paths,self.seconds(event.position().x()))
            event.acceptProposedAction()
