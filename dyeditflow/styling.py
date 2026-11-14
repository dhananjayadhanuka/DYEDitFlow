"""Versioned visual settings and shared Qt text painting for preview/export."""
from dataclasses import dataclass, field
import math
import re


def color_valid(value):
    return isinstance(value,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',value) is not None


@dataclass
class TextStyle:
    family: str = 'Nirmala UI'
    size: int = 32
    color: str = '#ffffff'
    bold: bool = False
    italic: bool = False
    position: str = 'bottom'
    backdrop: bool = True

    def validate(self):
        if not isinstance(self.family,str) or not 1<=len(self.family)<=128:
            raise ValueError('Choose a valid font family')
        if not isinstance(self.size,int) or not 8<=self.size<=200 or not color_valid(self.color):
            raise ValueError('Font size must be 8–200 pixels and color must be #RRGGBB')
        if self.position not in ('top','center','bottom','top_bar','bottom_bar'):
            raise ValueError('Invalid text position')
        if not all(isinstance(v,bool) for v in (self.bold,self.italic,self.backdrop)):
            raise ValueError('Invalid font style flags')


@dataclass
class FrameStyle:
    enabled: bool = False
    top: float = 23
    bottom: float = 34
    top_color: str = '#ffffff'
    bottom_color: str = '#eeeeee'
    top_text: str = ''
    bottom_text: str = ''
    top_style: TextStyle = field(default_factory=lambda:TextStyle(size=38,color='#111111',bold=True,position='top_bar',backdrop=False))
    bottom_style: TextStyle = field(default_factory=lambda:TextStyle(size=34,color='#111111',bold=True,position='bottom_bar',backdrop=False))

    def validate(self):
        if not isinstance(self.enabled,bool):
            raise ValueError('Invalid frame switch')
        if not all(isinstance(v,(int,float)) and math.isfinite(v) and 0<=v<=50 for v in (self.top,self.bottom)) or self.top+self.bottom>75:
            raise ValueError('Bar heights must be 0–50%, with a total of at most 75%')
        if not all(color_valid(v) for v in (self.top_color,self.bottom_color)):
            raise ValueError('Choose valid bar colors')
        if not all(isinstance(v,str) and len(v)<=2000 for v in (self.top_text,self.bottom_text)):
            raise ValueError('Bar captions must be at most 2000 characters')
        self.top_style.validate()
        self.bottom_style.validate()

    def geometry(self,height):
        top=round(height*self.top/200)*2 if self.enabled else 0
        bottom=round(height*self.bottom/200)*2 if self.enabled else 0
        return top,bottom,height-top-bottom


def load_style(data):
    return TextStyle(**data) if isinstance(data,dict) else data


def load_frame(data):
    if not isinstance(data,dict):
        return data
    data=dict(data)
    for key in ('top_style','bottom_style'):
        if key in data:
            data[key]=load_style(data[key])
    return FrameStyle(**data)


def paint_text(project,width,height,text,style,region=None):
    from PySide6.QtGui import QImage,QPainter,QColor,QFont
    from PySide6.QtCore import Qt,QRect
    top,bottom,content=project.frame.geometry(height)
    margin=max(4,round(width*.025))
    if region=='top' or style.position=='top_bar':
        y,h=0,top or height//4
    elif region=='bottom' or style.position=='bottom_bar':
        y,h=height-bottom if bottom else height*3//4,bottom or height//4
    elif style.position=='center':
        y,h=top+content//3,content//3
    elif style.position=='top':
        y,h=top,content//4
    else:
        y,h=top+content*3//4,content//4
    image=QImage(width,height,QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter=QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    font=QFont(style.family)
    font.setPixelSize(max(4,round(style.size*height/project.height)))
    font.setBold(style.bold)
    font.setItalic(style.italic)
    painter.setFont(font)
    if style.backdrop:
        painter.fillRect(0,y,width,h,QColor(0,0,0,140))
    painter.setPen(QColor(style.color))
    painter.drawText(QRect(margin,y+margin,max(1,width-2*margin),max(1,h-2*margin)),Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap,text)
    painter.end()
    return image
