"""Focused frame and typography inspector; edits are applied explicitly."""
from copy import deepcopy
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor,QFont
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QFormLayout,QGroupBox,QLabel,
    QPushButton,QCheckBox,QDoubleSpinBox,QSpinBox,QComboBox,QFontComboBox,
    QPlainTextEdit,QHBoxLayout,QColorDialog,QTabWidget,QScrollArea)
from .styling import TextStyle


class DesignPanel(QWidget):
    def __init__(self,window):
        super().__init__()
        self.editor=window
        root=QVBoxLayout(self)
        self.heading=QLabel('FRAME & TYPOGRAPHY')
        self.heading.setObjectName('sectionHeading')
        root.addWidget(self.heading)
        note=QLabel('Keep the full video visible. Add colored bars, captions and emoji around it.')
        note.setWordWrap(True)
        root.addWidget(note)
        preset=QPushButton('Social portrait preset (9:16)')
        preset.setObjectName('accentAction')
        preset.clicked.connect(self.social_preset)
        root.addWidget(preset)
        self.sections=QTabWidget()
        root.addWidget(self.sections,1)
        bars=QGroupBox('Top & bottom bars')
        form=QFormLayout(bars)
        self.enabled=QCheckBox('Enable frame bars')
        form.addRow(self.enabled)
        self.top=QDoubleSpinBox()
        self.bottom=QDoubleSpinBox()
        for spin in (self.top,self.bottom):
            spin.setRange(0,50)
            spin.setSuffix(' %')
        form.addRow('Top height',self.top)
        form.addRow('Bottom height',self.bottom)
        self.top_color=QPushButton()
        self.bottom_color=QPushButton()
        self.top_color.clicked.connect(lambda:self.pick_color(self.top_color))
        self.bottom_color.clicked.connect(lambda:self.pick_color(self.bottom_color))
        form.addRow('Top bar color',self.top_color)
        form.addRow('Bottom bar color',self.bottom_color)
        apply=QPushButton('Apply frame')
        apply.clicked.connect(self.apply_frame)
        form.addRow(apply)
        bars_scroll=QScrollArea()
        bars_scroll.setWidgetResizable(True)
        bars_scroll.setWidget(bars)
        self.sections.addTab(bars_scroll,'Bars')
        text=QGroupBox('Text & emoji')
        form=QFormLayout(text)
        self.target=QComboBox()
        self.target.addItems(['Top bar caption','Bottom bar caption','Selected text clip','Whole-video title'])
        self.target.currentIndexChanged.connect(self.load_text)
        form.addRow('Edit',self.target)
        self.content=QPlainTextEdit()
        self.content.setPlaceholderText('Type Sinhala / English and paste emoji here…')
        self.content.setMaximumHeight(90)
        form.addRow(self.content)
        emoji_row=QHBoxLayout()
        self.emoji=QComboBox()
        self.emoji.addItems(['😀','😂','❤️','🔥','👏','🎬','✨','😊'])
        emoji_row.addWidget(self.emoji)
        insert=QPushButton('Insert emoji')
        insert.clicked.connect(lambda:self.content.insertPlainText(self.emoji.currentText()))
        emoji_row.addWidget(insert)
        form.addRow(emoji_row)
        self.font_picker=QFontComboBox()
        self.size=QSpinBox()
        self.size.setRange(8,200)
        self.size.setSuffix(' px')
        form.addRow('Font family',self.font_picker)
        form.addRow('Font size',self.size)
        self.bold=QCheckBox('Bold')
        self.italic=QCheckBox('Italic')
        styles=QHBoxLayout()
        styles.addWidget(self.bold)
        styles.addWidget(self.italic)
        form.addRow(styles)
        self.text_color=QPushButton()
        self.text_color.clicked.connect(lambda:self.pick_color(self.text_color))
        form.addRow('Text color',self.text_color)
        self.position=QComboBox()
        self.position.addItems(['Video top','Video center','Video bottom','Top bar','Bottom bar'])
        form.addRow('Position',self.position)
        self.backdrop=QCheckBox('Text background strip')
        form.addRow(self.backdrop)
        apply_text=QPushButton('Apply text style')
        apply_text.setObjectName('accentAction')
        apply_text.clicked.connect(self.apply_text)
        form.addRow(apply_text)
        text_scroll=QScrollArea()
        text_scroll.setWidgetResizable(True)
        text_scroll.setWidget(text)
        self.sections.addTab(text_scroll,'Text style')
        apply_current=QPushButton('Apply changes')
        apply_current.setObjectName('accentAction')
        apply_current.clicked.connect(lambda:self.apply_frame() if self.sections.currentIndex()==0 else self.apply_text())
        root.addWidget(apply_current)
        preview=QPushButton('Preview full design')
        preview.clicked.connect(self.preview)
        root.addWidget(preview)
        hint=QLabel('Apply changes, then Preview full design. Emoji appearance depends on the installed font; try Segoe UI Emoji.')
        hint.setWordWrap(True)
        root.addWidget(hint)
        self.reload()

    def set_color(self,button,color):
        button.setProperty('chosenColor',color)
        button.setText(color.upper())
        contrast='#111111' if QColor(color).lightness()>145 else '#ffffff'
        button.setStyleSheet(f'background:{color}; color:{contrast}; border:1px solid #718099;')

    def pick_color(self,button):
        color=QColorDialog.getColor(QColor(button.property('chosenColor')),self,'Choose color')
        if color.isValid():
            self.set_color(button,color.name())

    def reload(self):
        frame=self.editor.project.frame
        self.enabled.setChecked(frame.enabled)
        self.top.setValue(frame.top)
        self.bottom.setValue(frame.bottom)
        self.set_color(self.top_color,frame.top_color)
        self.set_color(self.bottom_color,frame.bottom_color)
        self.load_text()

    def current_text(self):
        project=self.editor.project
        target=self.target.currentIndex()
        if target==0: return project.frame.top_text,project.frame.top_style
        if target==1: return project.frame.bottom_text,project.frame.bottom_style
        if target==3: return project.title,project.title_style
        row=self.editor.text_list.currentRow()
        if not 0<=row<len(project.text_clips):
            raise ValueError('Select a purple text clip or add text first')
        clip=project.text_clips[row]
        return clip.text,clip.style

    def load_text(self,*_):
        try:
            text,style=self.current_text()
        except ValueError:
            text,style='',TextStyle()
        self.content.setPlainText(text)
        self.font_picker.setCurrentFont(QFont(style.family))
        self.size.setValue(style.size)
        self.bold.setChecked(style.bold)
        self.italic.setChecked(style.italic)
        self.set_color(self.text_color,style.color)
        self.position.setCurrentIndex(('top','center','bottom','top_bar','bottom_bar').index(style.position))
        self.position.setEnabled(self.target.currentIndex()>=2)
        self.backdrop.setChecked(style.backdrop)

    def enable_composition(self):
        self.editor.scope_all.blockSignals(True)
        self.editor.scope_all.setChecked(True)
        self.editor.scope_all.blockSignals(False)
        self.editor.update_scope_limits()

    def apply_frame(self):
        if self.editor.job:
            return
        frame=deepcopy(self.editor.project.frame)
        frame.enabled=self.enabled.isChecked()
        frame.top,frame.bottom=self.top.value(),self.bottom.value()
        frame.top_color=self.top_color.property('chosenColor')
        frame.bottom_color=self.bottom_color.property('chosenColor')
        try:
            frame.validate()
            self.editor.checkpoint()
            self.editor.project.frame=frame
            self.enable_composition()
            self.editor.refresh(self.editor.active_list().currentRow())
        except ValueError as error:
            self.editor.error(error)

    def social_preset(self):
        if self.editor.job:
            return
        self.editor.checkpoint()
        self.editor.project.width,self.editor.project.height=720,1280
        frame=self.editor.project.frame
        frame.enabled=True
        frame.top,frame.bottom=23,34
        self.enable_composition()
        self.editor.refresh(self.editor.active_list().currentRow())
        self.reload()

    def apply_text(self):
        if self.editor.job:
            return
        try:
            _,previous=self.current_text()
            style=deepcopy(previous)
            style.family=self.font_picker.currentFont().family()
            style.size=self.size.value()
            style.bold=self.bold.isChecked()
            style.italic=self.italic.isChecked()
            style.color=self.text_color.property('chosenColor')
            style.backdrop=self.backdrop.isChecked()
            if self.target.currentIndex()>=2:
                style.position=('top','center','bottom','top_bar','bottom_bar')[self.position.currentIndex()]
            style.validate()
            text=self.content.toPlainText()
            if len(text)>2000:
                raise ValueError('Use at most 2000 characters')
            row=self.editor.text_list.currentRow()
            if self.target.currentIndex()==2 and not text.strip():
                raise ValueError('Text clip cannot be empty; use Delete to remove it')
            self.editor.checkpoint()
            project=self.editor.project
            target=self.target.currentIndex()
            if target==0: project.frame.top_text,project.frame.top_style=text,style
            elif target==1: project.frame.bottom_text,project.frame.bottom_style=text,style
            elif target==3: project.title,project.title_style=text,style
            else: project.text_clips[row].text,project.text_clips[row].style=text,style
            self.enable_composition()
            self.editor.refresh(self.editor.active_list().currentRow())
            if target==2:
                self.editor.text_list.setCurrentRow(row)
                self.editor.select_text(row)
        except ValueError as error:
            self.editor.error(error)

    def preview(self):
        self.enable_composition()
        self.editor.preview()
