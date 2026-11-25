from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import os
import tempfile
import time

# This laptop reported unsupported D3D11 VP9 hardware decoding. Use Qt's
# documented software-decoding policy unless the launcher explicitly overrides it.
os.environ.setdefault('QT_FFMPEG_DECODING_HW_DEVICE_TYPES', ',')

from PySide6.QtCore import Qt, QThread, Signal, QUrl, QTimer
from PySide6.QtGui import QAction, QKeySequence, QImageReader, QPixmap
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QListWidget, QLabel, QDoubleSpinBox, QFormLayout,
    QLineEdit, QComboBox, QFileDialog, QMessageBox, QSplitter, QProgressBar,
    QSlider, QGroupBox, QScrollArea, QCheckBox, QInputDialog, QTabWidget, QAbstractSpinBox, QPlainTextEdit)

from .model import Clip, AudioClip, TextClip, Project
from .engine import Renderer, inspect_media, Cancelled, is_image
from .cache import PreviewCache
from .timeline import Timeline
from .i18n import TEXT
from .parts import plan_parts, PartsExporter
from .design import DesignPanel
from .branding import APP_NAME,LEGACY_DATA_DIRECTORY


class PreviewVideo(QVideoWidget):
    clicked = Signal()

    def mousePressEvent(self, event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self.clicked.emit()
            event.accept()
        else:
            super().mousePressEvent(event)


class ImagePreview(QLabel):
    def setPixmap(self, pixmap):
        self.original_pixmap=pixmap
        self.fit_image()

    def fit_image(self):
        original=getattr(self,'original_pixmap',QPixmap())
        if not original.isNull():
            super().setPixmap(original.scaled(self.size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.fit_image()

    def clear(self):
        self.original_pixmap=QPixmap()
        super().clear()


class RenderJob(QThread):
    progress = Signal(float)
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, project, target, preview, cache=None, quality=480):
        super().__init__()
        self.project, self.target, self.preview = deepcopy(project), target, preview
        self.renderer = Renderer(cache)
        self.quality = quality

    def run(self):
        try:
            self.renderer.render(self.project, self.target, self.progress.emit, self.preview, self.quality)
            self.completed.emit(self.target)
        except Cancelled:
            self.failed.emit('Render cancelled')
        except Exception as error:
            self.failed.emit(str(error))


class PartsJob(QThread):
    progress=Signal(float)
    completed=Signal(str)
    failed=Signal(str)

    def __init__(self, plan):
        super().__init__()
        self.plan=deepcopy(plan)
        self.exporter=PartsExporter()
        self.renderer=self.exporter.renderer

    def run(self):
        try:
            self.exporter.export(self.plan,self.progress.emit)
            self.completed.emit('\n'.join(self.exporter.completed))
        except Exception as error:
            self.failed.emit(f'{error}\nCompleted files: {len(self.exporter.completed)}\n'+'\n'.join(self.exporter.completed))


class AudioExportJob(QThread):
    progress=Signal(float)
    completed=Signal(str)
    failed=Signal(str)

    def __init__(self,clip,path):
        super().__init__()
        self.clip,self.path=deepcopy(clip),path
        self.renderer=Renderer()

    def run(self):
        try:
            self.renderer.render_audio(self.clip,self.path,self.progress.emit)
            self.completed.emit(self.path)
        except Exception as error:
            self.failed.emit(str(error))


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project = Project([])
        self.filename = None
        self.dirty = False
        self.undo_stack, self.redo_stack = [], []
        self.job = None
        self.language = 'en'
        self.loading = False
        self.active_kind = 'video'
        self.cache = tempfile.TemporaryDirectory(prefix='dyedit-preview-')
        self.segment_cache = PreviewCache(Path(self.cache.name)/'segments')
        self.preview_mode = 'none'
        self.source_bounds = None
        self.source_offset = 0
        self.pending_source_position = None
        self.source_autoplay = False
        self.cursor = 0
        self.render_bounds=None
        self.range_ended=False
        self.scope_kind='video'
        self.scope_index=-1
        self.recovery = Path(os.environ.get('LOCALAPPDATA', tempfile.gettempdir())) / LEGACY_DATA_DIRECTORY / 'recovery.dyeproj'
        self.resize(1150, 760)
        self.setAcceptDrops(True)
        self.setWindowTitle(f'{APP_NAME} • Video Studio')
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.audio.setVolume(.7)
        self.player.setAudioOutput(self.audio)
        self.player.mediaStatusChanged.connect(self.source_loaded)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        top = QHBoxLayout()
        layout.addLayout(top)
        self.buttons = []
        for si, en, callback in [('නව Project', 'New', self.new), ('Project අරින්න', 'Open project', self.open), ('Project Save', 'Save project', self.save), ('Text එකතු කරන්න', 'Add text', lambda:self.edit_timed_text(True)), ('Preview හදන්න', 'Render preview', self.preview), ('Video Export (MP4)', 'Export video (MP4)', self.export)]:
            button = QPushButton(si)
            button.clicked.connect(callback)
            self.buttons.append((button, si, en))
            top.addWidget(button)
        self.lang = QComboBox()
        self.lang.addItems(['සිංහල', 'English'])
        self.lang.setCurrentIndex(1)
        self.lang.currentIndexChanged.connect(self.translate)
        top.addWidget(self.lang)
        self.theme = QComboBox()
        self.theme.addItems(['Dark', 'Light'])
        self.theme.currentIndexChanged.connect(self.set_theme)
        top.addWidget(self.theme)
        self.notice = QLabel('මුල් prototype එක • Video clips අනුපිළිවෙළට trim කර, preview සහ export කරන්න.')
        layout.addWidget(self.notice)
        self.preview_expanded=False
        split = QSplitter()
        layout.addWidget(split, 1)
        media = QWidget()
        left = QVBoxLayout(media)
        left.addWidget(QLabel('Video / Clips'))
        self.video_import=QPushButton('Video එකතු කරන්න')
        self.video_import.clicked.connect(self.import_files)
        self.buttons.append((self.video_import,'Video එකතු කරන්න','Import video'))
        self.image_import=QPushButton('Import images')
        self.image_import.clicked.connect(self.import_images)
        self.image_import.setToolTip('Choose frames per image on import. Drag the right edge of a photo clip to change its duration; zoom in for single frames.')
        self.buttons.append((self.image_import,'පින්තූර එකතු කරන්න','Import images'))
        detach=QPushButton('Separate source audio')
        detach.clicked.connect(self.detach_audio)
        left.addWidget(detach)
        self.clips = QListWidget()
        self.clips.currentRowChanged.connect(self.select)
        left.addWidget(self.clips)
        self.audio_import = QPushButton('Import audio / music')
        self.audio_import.clicked.connect(self.import_audio)
        self.audio_import.setToolTip('Import music/audio, or choose a video file to use only its soundtrack as an independent audio clip.')
        self.audio_import.setObjectName('accentAction')
        self.buttons.append((self.audio_import,'Audio / Music එකතු කරන්න','Import audio / music'))
        left.addWidget(QLabel('Audio / Music — video එක සමඟ මිශ්‍ර වේ'))
        self.audio_clips = QListWidget()
        self.audio_clips.currentRowChanged.connect(self.select_audio)
        left.addWidget(self.audio_clips)
        export_audio=QPushButton('Export selected audio (WAV)')
        export_audio.clicked.connect(self.export_audio)
        left.addWidget(export_audio)
        help_text = QLabel('Import: දැනට තිබෙන file එක තෝරන්න.\nSave project: නැවත edit කිරීමට .dyeproj\nExport video: බලන්න / share කරන්න .mp4')
        help_text.setWordWrap(True)
        left.addWidget(help_text)
        parts_row=QHBoxLayout()
        self.export_clip_button=QPushButton('Export selected clip')
        self.export_clip_button.clicked.connect(lambda:self.export_parts(True))
        parts_row.addWidget(self.export_clip_button)
        self.export_parts_button=QPushButton('Export all clips separately')
        self.export_parts_button.clicked.connect(lambda:self.export_parts(False))
        parts_row.addWidget(self.export_parts_button)
        for button in (self.export_clip_button,self.export_parts_button):
            button.setToolTip('Standalone video clips: source sound, trim, mute, volume/fades and title. Added music tracks are not included.')
        left.addLayout(parts_row)
        media_scroll=QScrollArea()
        media_scroll.setWidgetResizable(True)
        media_scroll.setWidget(media)
        media_scroll.setMinimumWidth(240)
        self.media_scroll=media_scroll
        self.import_panel=QWidget()
        import_layout=QVBoxLayout(self.import_panel)
        import_layout.setContentsMargins(0,0,0,0)
        for button in (self.video_import,self.image_import,self.audio_import):
            import_layout.addWidget(button)
        media_panel=QWidget()
        media_layout=QVBoxLayout(media_panel)
        media_layout.setContentsMargins(0,0,0,0)
        media_layout.addWidget(self.import_panel)
        media_layout.addWidget(media_scroll,1)
        self.media_panel=media_panel
        split.addWidget(media_panel)
        center = QWidget()
        center_layout = QVBoxLayout(center)
        self.preview_label = QLabel('Preview / වීඩියෝ පෙරදසුන')
        center_layout.addWidget(self.preview_label)
        self.preview_tools = QWidget()
        preview_tools = QHBoxLayout(self.preview_tools)
        preview_tools.setContentsMargins(0,0,0,0)
        source_button = QPushButton('Source ▶')
        source_button.setToolTip('Play the selected original clip immediately; titles, music and effects are not included')
        source_button.clicked.connect(self.source_preview)
        preview_tools.addWidget(source_button)
        self.quality = QComboBox()
        self.quality.addItems(['360p','480p','720p'])
        self.quality.setCurrentText('480p')
        self.quality.currentIndexChanged.connect(self.invalidate_preview)
        preview_tools.addWidget(self.quality)
        clear_cache = QPushButton('Clear cache')
        clear_cache.clicked.connect(self.clear_cache)
        preview_tools.addWidget(clear_cache)
        design_button=QPushButton('Frames & text')
        design_button.setObjectName('accentAction')
        design_button.clicked.connect(self.show_design)
        preview_tools.addWidget(design_button)
        self.enlarge_preview=QPushButton('Enlarge')
        self.enlarge_preview.setCheckable(True)
        self.enlarge_preview.setToolTip('Enlarge preview / restore editing layout (F11). Drag the divider above the timeline to resize it.')
        self.enlarge_preview.toggled.connect(self.set_preview_expanded)
        preview_tools.addWidget(self.enlarge_preview)
        center_layout.addWidget(self.preview_tools)
        self.video = PreviewVideo()
        self.video.clicked.connect(self.play)
        self.video.setMinimumSize(320, 180)
        self.video.setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatio)
        self.player.setVideoOutput(self.video)
        center_layout.addWidget(self.video, 1)
        self.blank_preview = ImagePreview('')
        self.blank_preview.setStyleSheet('background: black;')
        self.blank_preview.setMinimumSize(320,180)
        self.blank_preview.hide()
        center_layout.addWidget(self.blank_preview,1)
        playback = QHBoxLayout()
        play = QPushButton('▶ / Ⅱ')
        play.clicked.connect(self.play)
        playback.addWidget(play)
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.sliderMoved.connect(self.player.setPosition)
        self.player.positionChanged.connect(self.position_changed)
        self.player.durationChanged.connect(self.duration_changed)
        self.player.errorOccurred.connect(lambda *_: self.statusBar().showMessage(self.player.errorString()))
        playback.addWidget(self.seek)
        center_layout.addLayout(playback)
        split.addWidget(center)
        properties = QGroupBox('Properties / සැකසුම්')
        form = QFormLayout(properties)
        self.start = QDoubleSpinBox()
        self.end = QDoubleSpinBox()
        self.volume = QDoubleSpinBox()
        self.fade = QDoubleSpinBox()
        self.at = QDoubleSpinBox()
        self.at.setRange(0, 86400)
        self.at.setDecimals(3)
        self.at.setSuffix(' s')
        self.at.setToolTip('Audio playback starts at this position in the project. Trim start/end refer to the source file.')
        self.at.setEnabled(False)
        form.addRow('Audio starts at', self.at)
        for widget in (self.start, self.end, self.fade):
            widget.setRange(0, 86400)
            widget.setDecimals(3)
            widget.setSuffix(' s')
        self.volume.setRange(0, 2)
        self.volume.setSingleStep(.1)
        for label, widget in [('Trim start', self.start), ('Trim end', self.end), ('Volume (0–2)', self.volume), ('Fade in/out', self.fade)]:
            form.addRow(label, widget)
        self.mute = QCheckBox('Mute selected clip')
        self.mute.toggled.connect(self.toggle_mute)
        form.addRow(self.mute)
        apply = QPushButton('Apply trim / සැකසුම් යොදන්න')
        apply.clicked.connect(self.apply)
        form.addRow(apply)
        self.title = QLineEdit()
        self.title.setPlaceholderText('සිංහල / English')
        self.title.setMaxLength(2000)
        self.title.editingFinished.connect(self.change_title)
        form.addRow('Title (whole video)', self.title)
        text_buttons=QHBoxLayout()
        add_text=QPushButton('Add / edit text')
        add_text.clicked.connect(self.add_text)
        text_buttons.addWidget(add_text)
        remove_text=QPushButton('Remove text')
        remove_text.clicked.connect(self.remove_text)
        text_buttons.addWidget(remove_text)
        form.addRow(text_buttons)
        timed=QGroupBox('Timed text clips')
        timed_form=QFormLayout(timed)
        self.text_list=QListWidget()
        self.text_list.setMaximumHeight(100)
        self.text_list.currentRowChanged.connect(self.select_text)
        timed_form.addRow(self.text_list)
        self.text_start=QDoubleSpinBox()
        self.text_end=QDoubleSpinBox()
        for spin in (self.text_start,self.text_end):
            spin.setRange(0,86400)
            spin.setDecimals(3)
            spin.setSuffix(' s')
        timed_form.addRow('Text starts at',self.text_start)
        timed_form.addRow('Text ends at',self.text_end)
        for label,callback in [('Add timed text',lambda:self.edit_timed_text(True)),('Edit text / apply timing',lambda:self.edit_timed_text(False)),('Delete selected text',self.delete_text)]:
            button=QPushButton(label)
            button.clicked.connect(callback)
            timed_form.addRow(button)
        form.addRow(timed)
        self.preset = QComboBox()
        self.preset.addItems(['720p • 16:9', '1080p • 16:9', 'Shorts • 9:16'])
        self.preset.currentIndexChanged.connect(self.change_preset)
        form.addRow('Export size', self.preset)
        self.fps = QComboBox()
        self.fps.addItems(['24', '30', '60'])
        self.fps.setCurrentText('30')
        self.fps.currentIndexChanged.connect(self.change_fps)
        form.addRow('FPS', self.fps)
        self.info = QLabel('')
        self.info.setWordWrap(True)
        form.addRow(self.info)
        properties_scroll=QScrollArea()
        self.properties_scroll=properties_scroll
        properties_scroll.setWidgetResizable(True)
        properties_scroll.setWidget(properties)
        properties_scroll.setMinimumWidth(270)
        self.inspector_tabs=QTabWidget()
        self.inspector_tabs.addTab(properties_scroll,'Clip & text')
        self.design=DesignPanel(self)
        design_scroll=QScrollArea()
        design_scroll.setWidgetResizable(True)
        design_scroll.setWidget(self.design)
        self.inspector_tabs.addTab(design_scroll,'Frame design')
        self.inspector_tabs.setMinimumWidth(285)
        split.addWidget(self.inspector_tabs)
        split.setSizes([280, 580, 290])
        self.editor = split
        self.clip_tools=QWidget()
        edit_bar = QHBoxLayout(self.clip_tools)
        edit_bar.setContentsMargins(0,2,0,2)
        self.clip_tools_scroll=QScrollArea()
        self.clip_tools_scroll.setWidgetResizable(True)
        self.clip_tools_scroll.setWidget(self.clip_tools)
        self.clip_tools_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.clip_tools_scroll.setFixedHeight(58)
        layout.addWidget(self.clip_tools_scroll)
        self.clip_selection_label=QLabel('No clip selected')
        self.clip_selection_label.setFixedWidth(115)
        edit_bar.addWidget(self.clip_selection_label)
        self.timecode = QDoubleSpinBox()
        self.timecode.setDecimals(3)
        self.timecode.setSuffix(' s')
        self.timecode.setMaximumWidth(90)
        self.timecode.valueChanged.connect(self.seek_timeline)
        edit_bar.addWidget(QLabel('Playhead'))
        edit_bar.addWidget(self.timecode)
        self.split_button = QPushButton('Split / වෙන් කරන්න (Ctrl+B)')
        self.split_button.setToolTip('Split the selected video/audio clip at the playhead (Ctrl+B)')
        self.split_button.clicked.connect(self.split_clip)
        edit_bar.addWidget(self.split_button)
        self.clip_buttons={}
        for name in ('←','→','Duplicate','Delete','Mute','Trim area','Text','Voice','Undo','Redo'):
            button=QPushButton(name)
            button.setToolTip({'←':'Move video order left / nudge audio or text one frame earlier','→':'Move video order right / nudge audio or text one frame later','Trim area':'Keep only the selected area in the targeted clip','Voice':'Separate the selected video soundtrack into an audio clip'}.get(name,name))
            button.clicked.connect(lambda checked=False,action=name:self.clip_action(action))
            self.clip_buttons[name]=button
            edit_bar.addWidget(button)
        edit_bar.addStretch()
        edit_bar.addWidget(QLabel('Timeline zoom'))
        self.zoom = QSlider(Qt.Orientation.Horizontal)
        self.zoom.setRange(5,2000)
        self.zoom.setValue(50)
        self.zoom.setMaximumWidth(85)
        edit_bar.addWidget(self.zoom)
        self.timeline = Timeline()
        self.timeline.selected.connect(self.timeline_select)
        self.timeline.seeked.connect(self.seek_timeline)
        self.timeline.audio_moved.connect(self.move_audio)
        self.timeline.video_moved.connect(self.reorder_video)
        self.timeline.image_resized.connect(self.resize_image)
        self.timeline.files_dropped.connect(self.timeline_drop)
        self.timeline.text_moved.connect(self.move_text)
        self.timeline.range_changed.connect(self.set_range)
        self.timeline.range_finished.connect(self.range_finished)
        self.zoom.valueChanged.connect(self.timeline.set_zoom)
        self.timeline_scroll = QScrollArea()
        self.timeline_scroll.setWidget(self.timeline)
        self.timeline_scroll.setMinimumHeight(110)
        self.timeline_scroll.setMaximumHeight(230)
        layout.addWidget(self.timeline_scroll)
        self.range_tools=QWidget()
        range_bar=QHBoxLayout(self.range_tools)
        range_bar.setContentsMargins(0,0,0,0)
        self.range_mode=QCheckBox('Select range')
        self.range_mode.toggled.connect(lambda checked:setattr(self.timeline,'select_range',checked))
        range_bar.addWidget(self.range_mode)
        self.scope_label=QLabel('Video')
        range_bar.addWidget(self.scope_label)
        self.scope_all=QCheckBox('All tracks')
        self.scope_all.toggled.connect(lambda:self.update_scope_limits(True))
        range_bar.addWidget(self.scope_all)
        self.range_start=QDoubleSpinBox()
        self.range_end=QDoubleSpinBox()
        for label,spin in [('In',self.range_start),('Out',self.range_end)]:
            spin.setDecimals(3)
            spin.setSuffix(' s')
            spin.valueChanged.connect(self.range_values_changed)
            range_bar.addWidget(QLabel(label))
            range_bar.addWidget(spin)
        self.range_info=QLabel('')
        range_bar.addWidget(self.range_info)
        range_bar.addStretch()
        self.range_load=QPushButton('Load selected area')
        self.range_load.clicked.connect(self.load_selected_area)
        range_bar.addWidget(self.range_load)
        self.range_keep=QPushButton('Keep this piece')
        self.range_keep.clicked.connect(self.keep_piece)
        range_bar.addWidget(self.range_keep)
        self.range_export=QPushButton('Export range')
        self.range_export.clicked.connect(self.export_range)
        range_bar.addWidget(self.range_export)
        clear_range=QPushButton('Clear range')
        clear_range.clicked.connect(lambda:self.set_range(0,0))
        range_bar.addWidget(clear_range)
        self.range_tools_scroll=QScrollArea()
        self.range_tools_scroll.setWidgetResizable(True)
        self.range_tools_scroll.setWidget(self.range_tools)
        self.range_tools_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.range_tools_scroll.setFixedHeight(58)
        # Keep area selection above the timeline, reachable on 1366x768 screens.
        layout.insertWidget(layout.indexOf(self.timeline_scroll),self.range_tools_scroll)
        # Split the workspace vertically so the viewer can borrow timeline height.
        timeline_panel=QWidget()
        timeline_layout=QVBoxLayout(timeline_panel)
        timeline_layout.setContentsMargins(0,0,0,0)
        for widget in (self.clip_tools_scroll,self.range_tools_scroll,self.timeline_scroll):
            layout.removeWidget(widget)
            timeline_layout.addWidget(widget,1 if widget is self.timeline_scroll else 0)
        layout.removeWidget(split)
        self.workspace_split=QSplitter(Qt.Orientation.Vertical)
        self.workspace_split.setChildrenCollapsible(False)
        self.workspace_split.setHandleWidth(8)
        self.workspace_split.addWidget(split)
        self.workspace_split.addWidget(timeline_panel)
        self.workspace_split.setStretchFactor(0,1)
        self.workspace_split.setStretchFactor(1,0)
        self.workspace_split.setSizes([430,230])
        self.timeline_panel=timeline_panel
        layout.insertWidget(2,self.workspace_split,1)
        toggle_preview=QAction(self)
        toggle_preview.setShortcut('F11')
        toggle_preview.triggered.connect(lambda:self.enlarge_preview.setChecked(not self.preview_expanded))
        self.addAction(toggle_preview)
        self.restore_preview_action=QAction(self)
        self.restore_preview_action.setShortcut('Esc')
        self.restore_preview_action.setEnabled(False)
        self.restore_preview_action.triggered.connect(lambda:self.enlarge_preview.setChecked(False))
        self.addAction(self.restore_preview_action)
        bottom = QHBoxLayout()
        self.progress = QProgressBar()
        bottom.addWidget(self.progress)
        self.cancel = QPushButton('Cancel / නවත්වන්න')
        self.cancel.setEnabled(False)
        self.cancel.clicked.connect(lambda: self.job.renderer.cancel() if self.job else None)
        bottom.addWidget(self.cancel)
        layout.addLayout(bottom)
        for key, callback in [('Ctrl+N', self.new), ('Ctrl+O', self.open), ('Ctrl+S', self.save), ('Ctrl+E', self.export), ('Ctrl+Z', self.undo), ('Ctrl+Y', self.redo), ('Ctrl+B', self.split_clip), ('Space', self.play), ('Delete', self.delete_selected)]:
            action = QAction(self)
            action.setShortcut(QKeySequence(key))
            action.triggered.connect(callback)
            self.addAction(action)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.autosave)
        self.timer.start(120000)
        self.set_theme()
        self.refresh()
        self.static_translations = []
        for widget in self.findChildren(QWidget):
            for getter,setter in [('text','setText'),('title','setTitle'),('toolTip','setToolTip')]:
                if hasattr(widget,getter) and hasattr(widget,setter):
                    value = getattr(widget,getter)()
                    if value in TEXT:
                        self.static_translations.append((widget,setter,TEXT[value]))
        self.translate()
        QTimer.singleShot(0, self.offer_recovery)

    def error(self, error):
        message = str(error)
        if self.language=='en' and any('\u0d80'<=c<='\u0dff' for c in message):
            # Legacy bilingual messages separate the complete English message with '/'.
            message = message.split(' / ')[0]
        QMessageBox.warning(self, APP_NAME, message)

    def show_design(self):
        self.design.reload()
        if self.timeline.selection[0]=='text' and self.text_list.currentRow()>=0:
            self.design.target.setCurrentIndex(2)
            self.design.sections.setCurrentIndex(1)
        self.inspector_tabs.setCurrentIndex(1)

    def t(self, english, sinhala):
        return english if self.language=='en' else sinhala

    def update_preview_label(self):
        if self.preview_mode=='source':
            text = self.t('SOURCE • original clip only; no titles, mixed music or effects','මුල් clip එක • මාතෘකා, මිශ්‍ර music සහ effects ඇතුළත් නැහැ')
        elif self.preview_mode=='project':
            text = self.t(f'PROJECT • {self.quality.currentText()} • titles, mixed audio and effects',f'Project පෙරදසුන • {self.quality.currentText()} • මාතෘකා, Audio සහ effects සමඟ')
            if self.render_bounds:
                start,end=self.render_bounds
                text=self.t(f'SELECTED AREA • {start:.3f}–{end:.3f} s • {self.quality.currentText()}',f'තෝරාගත් කොටස • {start:.3f}–{end:.3f} s • {self.quality.currentText()}')
        else:
            text = self.t('Preview • click the timeline to see a source frame','පෙරදසුන • Frame එකක් බලන්න timeline එක click කරන්න')
        self.preview_label.setText(text)

    def translate(self):
        self.language = 'si' if self.lang.currentIndex() == 0 else 'en'
        for button, si, en in self.buttons:
            button.setText(si if self.language == 'si' else en)
        for widget,setter,pair in getattr(self,'static_translations',[]):
            getattr(widget,setter)(pair[0 if self.language=='en' else 1])
        self.lang.setItemText(0,self.t('Sinhala','සිංහල'))
        self.theme.setItemText(0,self.t('Dark','අඳුරු'))
        self.theme.setItemText(1,self.t('Light','ආලෝක'))
        self.title.setPlaceholderText(self.t('Sinhala or English title','සිංහල හෝ English මාතෘකාව'))
        self.update_preview_label()
        self.update_enlarge_label()
        self.statusBar().clearMessage()
        self.range_values_changed()
        self.update_clip_tools()
        self.notice.setText(self.t('Choose a clip to edit • Frames & text for captions and colored bars • Preview before export','Clip එකක් තෝරන්න • පාට bars සහ captions සඳහා Frames & text • Export කිරීමට පෙර Preview බලන්න'))

    def set_preview_expanded(self, expanded):
        if expanded==self.preview_expanded:
            return
        if expanded:
            self.saved_editor_sizes=self.editor.sizes()
            self.saved_workspace_sizes=self.workspace_split.sizes()
        self.preview_expanded=expanded
        self.media_panel.setVisible(not expanded)
        self.inspector_tabs.setVisible(not expanded)
        self.timeline_panel.setVisible(not expanded)
        self.restore_preview_action.setEnabled(expanded)
        self.update_enlarge_label()
        if not expanded:
            self.editor.setSizes(self.saved_editor_sizes)
            self.workspace_split.setSizes(self.saved_workspace_sizes)

    def update_enlarge_label(self):
        self.enlarge_preview.setText(self.t('Restore layout','මුල් සැලැස්ම') if self.preview_expanded else self.t('Enlarge','ලොකු කරන්න'))

    def set_theme(self):
        dark=self.theme.currentIndex()==0
        bg,fg,panel,edge=('#121821','#e8edf6','#202c3d','#364860') if dark else ('#f2f5f9','#203047','#ffffff','#c6d0df')
        button_bg,button_fg,button_edge,hover,pressed=(panel,fg,edge,'#293d52','#334d65') if dark else ('#dbeafe','#1e40af','#a9c5f7','#bfdbfe','#93c5fd')
        accent,accent_fg,accent_hover=('#34c5b2','#09231e','#54d6c5') if dark else ('#0f766e','#ffffff','#115e59')
        disabled_bg,disabled_fg=('#1b2533','#8390a3') if dark else ('#e8edf4','#64748b')
        self.setStyleSheet(f'''QWidget {{ background:{bg}; color:{fg}; font-size:13px; }}
QPushButton,QComboBox,QDoubleSpinBox,QSpinBox,QLineEdit {{ background:{panel}; padding:6px; border:1px solid {edge}; border-radius:5px; }}
QPushButton {{ background:{button_bg}; color:{button_fg}; border-color:{button_edge}; }}
QPushButton:hover {{ background:{hover}; border-color:#35c6b6; }}
QPushButton:pressed {{ background:{pressed}; }}
QPushButton:focus {{ border:2px solid {accent}; padding:5px; }}
QPushButton#accentAction {{ background:{accent}; color:{accent_fg}; font-weight:bold; border:1px solid {accent}; }}
QPushButton#accentAction:hover {{ background:{accent_hover}; }}
QPushButton#accentAction:pressed {{ background:{accent_hover}; border:2px solid {button_fg}; padding:5px; }}
QPushButton:disabled,QPushButton#accentAction:disabled {{ background:{disabled_bg}; color:{disabled_fg}; border:1px solid {edge}; }}
QListWidget,QPlainTextEdit {{ background:{panel}; border:1px solid {edge}; border-radius:5px; }}
QListWidget::item {{ padding:9px; }} QListWidget::item:selected {{ background:#27658a; color:white; }}
QGroupBox {{ border:1px solid {edge}; border-radius:7px; margin-top:14px; padding:12px 8px 6px; }}
QGroupBox::title {{ subcontrol-origin:margin; left:12px; padding:0 4px; font-weight:bold; }}
QTabWidget::pane {{ border:1px solid {edge}; }} QTabBar::tab {{ padding:10px 16px; background:{panel}; }}
QTabBar::tab:selected {{ border-bottom:3px solid #34c5b2; }} QSplitter::handle {{ background:{edge}; }}
QScrollArea {{ border:0; }} QProgressBar {{ border:1px solid {edge}; border-radius:4px; text-align:center; }}
QProgressBar::chunk {{ background:#34c5b2; }} QLabel#sectionHeading {{ color:{accent}; font-weight:bold; }}''')

    def checkpoint(self):
        self.undo_stack.append(deepcopy(self.project))
        self.undo_stack = self.undo_stack[-100:]
        self.redo_stack.clear()
        self.dirty = True
        self.invalidate_preview()
        self.progress.setValue(0)
        self.statusBar().showMessage(self.t('Project changed — render preview again','Project එක වෙනස් කළා — Preview නැවත හදන්න'))
        self.update_clip_tools()

    def clip_target(self):
        kind,index=self.timeline.selection
        entries={'video':self.project.clips,'audio':self.project.audio_clips,'text':self.project.text_clips}.get(kind,[])
        return (kind,index,entries[index]) if 0<=index<len(entries) else (None,-1,None)

    def update_clip_tools(self):
        if not hasattr(self,'clip_buttons') or not hasattr(self,'timeline'):
            return
        kind,index,clip=self.clip_target()
        busy=self.job is not None
        if clip is None:
            self.clip_selection_label.setText(self.t('No clip selected','Clip එකක් තෝරන්න'))
            self.clip_selection_label.setToolTip('')
        else:
            name=clip.text if kind=='text' else Path(clip.path).name
            self.clip_selection_label.setText(f'{kind.upper()} {index+1}: {name[:9]}…')
            self.clip_selection_label.setToolTip(name)
        self.split_button.setEnabled(not busy and kind in ('video','audio'))
        for name,button in self.clip_buttons.items():
            enabled=clip is not None
            if name=='Text': enabled=True
            elif name=='Voice': enabled=kind=='video'
            elif name=='Mute': enabled=kind in ('video','audio')
            elif name=='Trim area': enabled=kind in ('video','audio') and self.selected_bounds() is not None and not self.scope_all.isChecked()
            elif name=='Undo': enabled=bool(self.undo_stack)
            elif name=='Redo': enabled=bool(self.redo_stack)
            button.setEnabled(enabled and not busy)
        self.clip_buttons['Mute'].setText(self.t('Unmute','හඬ දමන්න') if clip and getattr(clip,'muted',False) else self.t('Mute','නිහඬ කරන්න'))

    def clip_action(self,action):
        if self.job:
            return
        if action=='Undo': self.undo(); return
        if action=='Redo': self.redo(); return
        if action=='Text': self.edit_timed_text(True); return
        kind,index,clip=self.clip_target()
        if clip is None:
            return
        if action=='Delete':
            self.delete_text() if kind=='text' else self.delete()
        elif action=='Duplicate':
            if kind=='text':
                self.checkpoint()
                self.project.text_clips.insert(index+1,deepcopy(clip))
                self.refresh()
                self.text_list.setCurrentRow(index+1)
                self.select_text(index+1)
            else: self.duplicate()
        elif action=='Mute' and kind in ('video','audio'):
            self.toggle_mute(not clip.muted)
        elif action=='Voice' and kind=='video': self.detach_audio()
        elif action=='Trim area': self.keep_piece()
        elif action in ('←','→'):
            delta=-1 if action=='←' else 1
            if kind=='video': self.move(delta)
            elif kind=='audio': self.move_audio(index,max(0,clip.at+delta/self.project.fps))
            else: self.move_text(index,max(0,clip.at+delta/self.project.fps))

    def invalidate_preview(self, *_):
        self.preview_mode = 'none'
        self.render_bounds=None
        self.range_ended=False
        self.source_bounds = None
        self.pending_source_position = None
        self.player.stop()
        self.player.setSource(QUrl())
        self.update_preview_label()

    def clear_cache(self):
        if not self.job:
            self.segment_cache.clear()
            self.statusBar().showMessage('Preview segment cache cleared')

    def duration_changed(self, value):
        self.seek.setRange(*(self.source_bounds if self.preview_mode=='source' and self.source_bounds else (0,value)))

    def source_loaded(self, status):
        if (self.preview_mode=='source' and self.source_bounds
                and status==QMediaPlayer.MediaStatus.LoadedMedia
                and self.pending_source_position is not None):
            self.seek.setRange(*self.source_bounds)
            target = self.pending_source_position
            self.pending_source_position = None
            self.seek.setValue(target)
            self.player.setPosition(target)
            if self.source_autoplay:
                self.player.play()
            else:
                self.player.pause()

    def position_changed(self, value):
        if self.preview_mode in ('none','image'):
            return
        if self.pending_source_position is not None:
            return  # Ignore positions from the previous source during a load.
        if self.preview_mode=='source' and not self.source_autoplay:
            # Paused scrubbing is driven by the requested timeline time, not delayed
            # decoder positions (including zero emitted on load/pause).
            return
        self.seek.setValue(value)
        if self.preview_mode=='source' and self.source_bounds:
            if value < self.source_bounds[0]:
                return
            if value >= self.source_bounds[1]:
                self.player.pause()
                value = self.source_bounds[1]
        if self.preview_mode=='project' and self.render_bounds:
            start,end=self.render_bounds
            if self.range_ended:
                return
            position=min(end,start+value/1000)
            if position>=end-0.001:
                self.range_ended=True
                self.player.pause()
            self.set_playhead(position)
        else:
            self.set_playhead(value/1000+(self.source_offset if self.preview_mode=='source' else 0))

    def set_playhead(self, value):
        self.cursor = min(self.project.duration,max(0,value))
        self.timecode.blockSignals(True)
        self.timecode.setValue(self.cursor)
        self.timecode.blockSignals(False)
        self.timeline.set_position(self.cursor)

    def seek_timeline(self, value):
        if self.job:
            return
        value = round(value*self.project.fps)/self.project.fps
        bounds=self.selected_bounds()
        if bounds:
            value=min(bounds[1],max(bounds[0],value))
        self.set_playhead(value)
        if bounds and self.render_bounds!=bounds:
            return  # Selection is pending: do not load/decode until explicitly confirmed.
        if self.preview_mode=='project':
            origin=self.render_bounds[0] if self.render_bounds else 0
            self.range_ended=False
            self.player.setPosition(round((self.cursor-origin)*1000))
            return
        # A click must show its frame even before a project preview is rendered.
        at = 0
        for index,clip in enumerate(self.project.clips):
            end = at+clip.duration
            if at <= self.cursor < end or (index==len(self.project.clips)-1 and self.cursor==end):
                local = min(max(0,self.cursor-at),max(0,clip.duration-1/self.project.fps))
                self.open_source(clip,at,clip.start+local,False)
                self.set_playhead(value)
                return
            at = end
        self.invalidate_preview()
        self.video.hide()
        self.blank_preview.clear()
        self.blank_preview.show()
        self.update_preview_label()

    def source_preview(self):
        row = self.active_list().currentRow()
        if row < 0 or self.job:
            return
        clip = self.active_entries()[row]
        at = clip.at if self.active_kind=='audio' else sum(c.duration for c in self.project.clips[:row])
        self.open_source(clip,at,clip.start,True)

    def open_source(self, clip, at, position, autoplay):
        if is_image(clip.path):
            self.invalidate_preview()
            reader=QImageReader(clip.path)
            reader.setAutoTransform(True)
            pixmap=QPixmap.fromImage(reader.read())
            self.blank_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.blank_preview.setPixmap(pixmap)
            self.video.hide()
            self.blank_preview.show()
            self.preview_mode='image'
            self.set_playhead(at+position-clip.start)
            if autoplay:
                self.preview()
            return
        url = QUrl.fromLocalFile(clip.path)
        reuse = self.preview_mode=='source' and self.player.source()==url
        if not reuse:
            self.invalidate_preview()
        else:
            self.player.pause()
        self.blank_preview.hide()
        self.video.show()
        self.preview_mode = 'source'
        self.source_bounds = (round(clip.start*1000),round(clip.end*1000))
        self.source_offset = at-clip.start
        self.source_autoplay = autoplay
        self.audio.setMuted(clip.muted)
        self.pending_source_position = round(position*1000)
        self.update_preview_label()
        if reuse and self.player.mediaStatus() not in (QMediaPlayer.MediaStatus.LoadingMedia,QMediaPlayer.MediaStatus.NoMedia):
            self.source_loaded(QMediaPlayer.MediaStatus.LoadedMedia)
        elif not reuse:
            self.player.setSource(url)
        if not autoplay:
            self.seek.setValue(round(position*1000))

    def timeline_select(self, kind, row):
        if kind=='text':
            self.text_list.setCurrentRow(row)
            self.select_text(row)
            self.focus_text(row)
            return
        self.active_kind = kind
        self.active_list().setCurrentRow(row)
        self.activate(kind,row)

    def move_audio(self, row, at):
        if self.job or at==self.project.audio_clips[row].at:
            return
        self.checkpoint()
        self.project.audio_clips[row].at = at
        self.active_kind = 'audio'
        self.refresh(row)

    def resize_image(self, row, duration):
        if self.job or not 0<=row<len(self.project.clips):
            return
        old=self.project.clips[row]
        if not is_image(old.path):
            return
        try:
            frames=max(1,round(duration*self.project.fps))
            clip=replace(old,end=old.start+frames/self.project.fps)
            if clip.end>86400 or clip.fade>clip.duration/2:
                raise ValueError('Remove the fade before shortening this image, and keep its end within 24 hours')
            clip.validate()
            if abs(clip.duration-old.duration)<1e-8:
                return
            self.checkpoint()
            self.project.clips[row]=clip
            self.active_kind='video'
            self.refresh(row)
            self.statusBar().showMessage(f'Image: {frames} frames / {clip.duration:.3f} s')
        except ValueError as error:
            self.error(error)

    def reorder_video(self, row, destination):
        if self.job or row==destination:
            return
        self.checkpoint()
        self.project.clips.insert(destination,self.project.clips.pop(row))
        self.active_kind = 'video'
        self.refresh(destination)

    def split_clip(self):
        row = self.active_list().currentRow()
        if row < 0 or self.job:
            return
        try:
            candidate = deepcopy(self.project)
            candidate.split(self.active_kind,row,self.cursor)
            self.checkpoint()
            self.project = candidate
            self.refresh(row+1)
        except (ValueError,IndexError) as error:
            self.error(error)

    def active_list(self):
        return self.audio_clips if self.active_kind == 'audio' else self.clips

    def active_entries(self):
        return self.project.audio_clips if self.active_kind == 'audio' else self.project.clips

    def refresh(self, row=0):
        self.loading = True
        self.clips.blockSignals(True)
        self.audio_clips.blockSignals(True)
        self.clips.clear()
        for n, clip in enumerate(self.project.clips):
            self.clips.addItem(f'{n+1:02}  {Path(clip.path).name}\n      {clip.start:.2f} → {clip.end:.2f} s  •  {clip.duration:.2f} s')
        self.audio_clips.clear()
        for n, clip in enumerate(self.project.audio_clips):
            self.audio_clips.addItem(f'♫ {n+1:02}  {Path(clip.path).name}\n      At {clip.at:.2f} s • {clip.duration:.2f} s • Volume {clip.volume:.2f}')
        self.title.setText(self.project.title)
        self.preset.setCurrentIndex({(1280,720):0, (1920,1080):1, (720,1280):2}.get((self.project.width,self.project.height),0))
        self.fps.setCurrentText(str(self.project.fps))
        selected = min(row, len(self.active_entries())-1)
        self.active_list().setCurrentRow(selected)
        self.clips.blockSignals(False)
        self.audio_clips.blockSignals(False)
        text_row=self.text_list.currentRow()
        self.text_list.blockSignals(True)
        self.text_list.clear()
        for text in self.project.text_clips:
            self.text_list.addItem(f'{text.at:.2f}–{text.end:.2f} s • {text.text[:40]}')
        self.text_list.setCurrentRow(min(text_row,len(self.project.text_clips)-1))
        self.text_list.blockSignals(False)
        self.load_properties(selected)
        self.timecode.setMaximum(self.project.duration)
        self.timeline.set_project(self.project,(self.active_kind,selected))
        scope_changed=False
        if selected>=0 and self.active_kind in ('video','audio'):
            scope_changed=(self.scope_kind,self.scope_index)!=(self.active_kind,selected)
            self.scope_kind,self.scope_index=self.active_kind,selected
        self.update_scope_limits(scope_changed)
        self.set_playhead(self.cursor)
        self.info.setText(f'{len(self.project.clips)} video • {len(self.project.audio_clips)} audio • {self.project.duration:.2f} s\nExport: {self.project.width} × {self.project.height} / {self.project.fps} FPS')
        self.loading = False
        self.update_clip_tools()
        if hasattr(self,'design'):
            self.design.reload()

    def select(self, row):
        self.activate('video', row)

    def select_audio(self, row):
        self.activate('audio', row)

    def activate(self, kind, row):
        if row < 0 or self.loading:
            return
        self.active_kind = kind
        other = self.clips if kind == 'audio' else self.audio_clips
        other.blockSignals(True)
        other.setCurrentRow(-1)
        other.blockSignals(False)
        self.load_properties(row)
        self.timeline.selection = (kind,row)
        self.timeline.update()
        if hasattr(self,'scope_all'):
            changed=(self.scope_kind,self.scope_index)!=(kind,row)
            self.scope_kind,self.scope_index=kind,row
            if changed:
                self.scope_all.blockSignals(True)
                self.scope_all.setChecked(False)
                self.scope_all.blockSignals(False)
            self.update_scope_limits(changed)
        self.update_clip_tools()

    def load_properties(self, row):
        for widget in (self.start,self.end,self.volume,self.fade):
            widget.setEnabled(True)
        self.at.setEnabled(self.active_kind == 'audio')
        self.mute.blockSignals(True)
        self.mute.setEnabled(0<=row<len(self.active_entries()))
        self.mute.setChecked(self.active_entries()[row].muted if 0<=row<len(self.active_entries()) else False)
        self.mute.blockSignals(False)
        if 0 <= row < len(self.active_entries()):
            clip = self.active_entries()[row]
            self.start.setValue(clip.start)
            self.end.setValue(clip.end)
            self.volume.setValue(clip.volume)
            self.fade.setValue(clip.fade)
            self.at.setValue(clip.at if isinstance(clip, AudioClip) else 0)
        else:
            for widget in (self.start, self.end, self.volume, self.fade, self.at):
                widget.setValue(0)

    def import_files(self):
        if self.job:
            return
        paths, _ = QFileDialog.getOpenFileNames(self, 'Import existing videos — select files, not a new name', '', 'Video (*.mp4 *.mov *.mkv *.avi *.webm);;All files (*)')
        self.add_files(paths)

    def import_images(self):
        if self.job:
            return
        paths, _ = QFileDialog.getOpenFileNames(self, self.t('Import still images', 'පින්තූර එකතු කරන්න'), '', 'Images (*.png *.jpg *.jpeg *.bmp *.webp)')
        if not paths:
            return
        frames, accepted=QInputDialog.getInt(self,self.t('Image timing','පින්තූර කාලය'),self.t(f'Frames per image ({self.project.fps} FPS). Use 1 for frame-by-frame animation:',f'එක් පින්තූරයක frames ගණන ({self.project.fps} FPS). Animation සඳහා 1 යොදන්න:'),5*self.project.fps,1,86400*self.project.fps)
        if accepted:
            self.add_files(paths,image_frames=frames)

    def import_audio(self):
        if self.job:
            return
        paths, _ = QFileDialog.getOpenFileNames(self, self.t('Import audio / music or sound from video', 'Audio / Music හෝ Video එකක හඬ එකතු කරන්න'), '', 'Audio or video sound (*.mp3 *.wav *.aac *.m4a *.flac *.ogg *.wma *.mp4 *.mov *.mkv *.avi *.webm);;Audio (*.mp3 *.wav *.aac *.m4a *.flac *.ogg *.wma);;Video soundtrack (*.mp4 *.mov *.mkv *.avi *.webm);;All files (*)')
        self.add_files(paths, 'audio')

    def add_files(self, paths, kind=None, at=0, image_frames=None):
        if self.job or not paths:
            return
        videos, audios = [], []
        for path in paths:
            try:
                meta = inspect_media(path)
                is_audio = kind == 'audio' or not meta['video']
                if is_audio:
                    if not meta['audio']:
                        raise ValueError('This file has no audio stream')
                    audios.append(AudioClip(str(Path(path).resolve()), 0, meta['duration'], at=at))
                else:
                    videos.append(Clip(str(Path(path).resolve()), 0, ((image_frames/self.project.fps) if image_frames is not None else 5.0) if meta.get('image') else meta['duration']))
            except Exception as error:
                self.error(f'{Path(path).name}: {error}')
        if videos or audios:
            self.checkpoint()
            self.project.clips.extend(videos)
            self.project.audio_clips.extend(audios)
            self.active_kind = 'audio' if audios else 'video'
            self.refresh(len(self.active_entries())-1)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() and not self.job:
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.add_files([url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()])

    def timeline_drop(self, paths, at):
        self.add_files(paths, at=round(min(86400,max(0,at))*self.project.fps)/self.project.fps)

    def apply(self):
        row = self.active_list().currentRow()
        if row < 0 or self.job:
            return
        try:
            old = self.active_entries()[row]
            values = (old.path, self.start.value(), self.end.value(), self.volume.value(), self.fade.value())
            clip = AudioClip(*values, self.at.value(), muted=old.muted) if self.active_kind == 'audio' else Clip(*values, muted=old.muted)
            clip.validate()
            if clip.end > inspect_media(clip.path)['duration'] + .05:
                raise ValueError('Trim end exceeds source duration')
            self.checkpoint()
            self.active_entries()[row] = clip
            self.refresh(row)
        except Exception as error:
            self.error(error)

    def change_title(self):
        if not self.loading and not self.job and self.title.text() != self.project.title:
            self.checkpoint()
            self.project.title = self.title.text()

    def toggle_mute(self, checked):
        row=self.active_list().currentRow()
        if row<0 or self.job or self.loading:
            return
        self.checkpoint()
        self.active_entries()[row].muted=checked
        self.refresh(row)

    def detach_audio(self):
        row=self.clips.currentRow()
        if row<0 or self.job:
            self.error(self.t('Select a video clip first','මුලින් Video clip එකක් තෝරන්න'))
            return
        try:
            if not inspect_media(self.project.clips[row].path)['audio']:
                raise ValueError('This video has no source audio')
            candidate=deepcopy(self.project)
            index=candidate.detach_audio(row)
            self.checkpoint()
            self.project=candidate
            self.active_kind='audio'
            self.refresh(index)
        except Exception as error:
            self.error(error)

    def select_text(self,row):
        if 0<=row<len(self.project.text_clips):
            for listing in (self.clips,self.audio_clips):
                listing.blockSignals(True)
                listing.setCurrentRow(-1)
                listing.blockSignals(False)
            for widget in (self.start,self.end,self.volume,self.fade,self.at,self.mute):
                widget.setEnabled(False)
            text=self.project.text_clips[row]
            self.text_start.setValue(text.at)
            self.text_end.setValue(text.end)
            self.timeline.selection=('text',row)
            self.timeline.update()
            self.update_clip_tools()

    def focus_text(self,row):
        if not 0<=row<len(self.project.text_clips):
            return
        clip=self.project.text_clips[row]
        self.inspector_tabs.setCurrentIndex(0)
        self.properties_scroll.ensureWidgetVisible(self.text_list)
        lane=1+max(1,len(self.project.audio_clips))+row
        self.timeline_scroll.ensureVisible(round(self.timeline.margin+clip.at*self.timeline.pixels_per_second),self.timeline.ruler+lane*self.timeline.lane+20)

    def edit_timed_text(self,add):
        if self.job:
            return
        row=self.text_list.currentRow()
        if not add and row<0:
            return
        existing='' if add else self.project.text_clips[row].text
        text,ok=QInputDialog.getMultiLineText(self,self.t('Timed text','වේලාවට පෙන්වන Text'),self.t('Enter Sinhala or English text:','සිංහල හෝ English text එක දාන්න:'),existing)
        if not ok:
            return
        at=self.cursor if add else self.text_start.value()
        end=at+3 if add else self.text_end.value()
        clip=TextClip(text,at,end) if add else replace(self.project.text_clips[row],text=text,at=at,end=end)
        try:
            clip.validate()
            self.checkpoint()
            if add:
                self.project.text_clips.append(clip)
                row=len(self.project.text_clips)-1
            else:
                self.project.text_clips[row]=clip
            self.refresh(self.active_list().currentRow())
            self.text_list.setCurrentRow(row)
            self.select_text(row)
            self.focus_text(row)
            self.statusBar().showMessage(self.t('Text added. Adjust Text starts at / Text ends at; use All tracks + Render preview to see the overlay.','Text එක එකතු කළා. වේලාව සකස් කර All tracks සහ Render preview ඔබන්න.'))
        except ValueError as error:
            self.error(error)

    def delete_text(self):
        row=self.text_list.currentRow()
        if row>=0 and not self.job:
            self.checkpoint()
            self.project.text_clips.pop(row)
            self.refresh(self.active_list().currentRow())

    def move_text(self,row,at):
        if self.job:
            return
        clip=self.project.text_clips[row]
        end=at+clip.duration
        if end>86400:
            return
        self.checkpoint()
        clip.at,clip.end=at,end
        self.refresh(self.active_list().currentRow())
        self.text_list.setCurrentRow(row)
        self.select_text(row)

    def add_text(self):
        if self.job:
            return
        text,accepted=QInputDialog.getMultiLineText(self,self.t('Add text','Text එකතු කරන්න'),self.t('Title shown across the whole video (up to 2000 characters):','මුළු video එක පුරා පෙන්වන මාතෘකාව (අකුරු 2000 දක්වා):'),self.title.text())
        if accepted:
            if len(text)>2000:
                self.error(self.t('Use at most 2000 characters','අකුරු 2000කට වඩා භාවිත කරන්න එපා'))
                return
            self.title.setText(text)
            self.change_title()

    def remove_text(self):
        if not self.job:
            self.title.clear()
            self.change_title()

    def change_preset(self):
        if not self.loading and not self.job:
            self.checkpoint()
            self.project.width, self.project.height = [(1280,720),(1920,1080),(720,1280)][self.preset.currentIndex()]
            self.refresh(self.active_list().currentRow())

    def change_fps(self):
        if not self.loading and not self.job:
            self.checkpoint()
            self.project.fps = int(self.fps.currentText())
            self.refresh(self.active_list().currentRow())

    def move(self, delta):
        row = self.active_list().currentRow()
        if self.job or not 0 <= row+delta < len(self.active_entries()) or row < 0:
            return
        self.checkpoint()
        entries = self.active_entries()
        entries[row], entries[row+delta] = entries[row+delta], entries[row]
        self.refresh(row+delta)

    def duplicate(self):
        row = self.active_list().currentRow()
        if row >= 0 and not self.job:
            self.checkpoint()
            self.active_entries().insert(row+1, deepcopy(self.active_entries()[row]))
            self.refresh(row+1)

    def delete_selected(self):
        if isinstance(QApplication.focusWidget(),(QLineEdit,QPlainTextEdit,QAbstractSpinBox)):
            return
        self.clip_action('Delete')

    def delete(self):
        row = self.active_list().currentRow()
        if row >= 0 and not self.job and not isinstance(QApplication.focusWidget(), (QLineEdit, QDoubleSpinBox)):
            self.checkpoint()
            self.active_entries().pop(row)
            self.refresh(row)

    def undo(self):
        if self.undo_stack and not self.job:
            self.redo_stack.append(deepcopy(self.project))
            self.project = self.undo_stack.pop()
            self.dirty = True
            self.invalidate_preview()
            self.refresh()

    def redo(self):
        if self.redo_stack and not self.job:
            self.undo_stack.append(deepcopy(self.project))
            self.project = self.redo_stack.pop()
            self.dirty = True
            self.invalidate_preview()
            self.refresh()

    def confirm_discard(self):
        if self.job:
            return False
        if not self.dirty:
            return True
        answer = QMessageBox.question(self, self.t('Unsaved project','Save නොකළ Project එක'), self.t('Save changes?','වෙනස්කම් Save කරන්නද?'), QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
        return self.save() if answer == QMessageBox.StandardButton.Save else answer == QMessageBox.StandardButton.Discard

    def new(self):
        if self.confirm_discard():
            self.invalidate_preview()
            self.project, self.filename = Project([]), None
            self.undo_stack.clear()
            self.redo_stack.clear()
            self.dirty = False
            self.refresh()

    def open(self):
        if not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, 'Open project', '', f'{APP_NAME} project (*.dyeproj)')
        if path:
            try:
                project = Project.load(path)
                self.invalidate_preview()
                self.project, self.filename, self.dirty = project, path, False
                self.undo_stack.clear()
                self.redo_stack.clear()
                self.refresh()
            except Exception as error:
                self.error(error)

    def save(self):
        if self.job:
            return False
        path = self.filename
        if not path:
            folder = Path.home() / 'Documents' / 'My Video Projects'
            path, _ = QFileDialog.getSaveFileName(self, 'Save project', str(folder / 'Untitled.dyeproj'), f'{APP_NAME} project (*.dyeproj)')
        if not path:
            return False
        if not path.lower().endswith('.dyeproj'):
            path += '.dyeproj'
        try:
            self.change_title()
            self.project.save(path)
            self.filename, self.dirty = path, False
            self.recovery.unlink(missing_ok=True)
            self.statusBar().showMessage(self.t(f'Project saved: {path} — use Export video for MP4',f'Project Save කළා: {path} — MP4 සඳහා Export video භාවිත කරන්න'))
            self.setWindowTitle(f'{APP_NAME} • {Path(path).name}')
            return True
        except Exception as error:
            self.error(error)
            return False

    def autosave(self):
        if self.dirty and (self.project.clips or self.project.audio_clips or self.project.text_clips) and not self.job:
            try:
                self.project.save(self.recovery)
            except Exception as error:
                self.statusBar().showMessage(f'Autosave failed: {error}')

    def offer_recovery(self):
        if self.recovery.exists() and QMessageBox.question(self, self.t('Recovery','නැවත ලබාගැනීම'), self.t('Recover the last autosaved project?','කලින් Project එක නැවත ගන්නද?')) == QMessageBox.StandardButton.Yes:
            try:
                self.project = Project.load(self.recovery)
                self.dirty = True
                self.refresh()
            except Exception as error:
                self.error(error)

    def preview(self):
        if not self.job:
            if self.preview_mode=='project' and not self.player.source().isEmpty():
                if self.render_bounds and self.cursor>=self.render_bounds[1]-.001:
                    self.range_ended=False
                    self.player.setPosition(0)
                self.player.play()
                return
            self.start_render(str(Path(self.cache.name) / f'preview-{time.time_ns()}.mp4'), True)

    def export(self):
        if self.job:
            return
        if not self.project.clips and not self.project.audio_clips and not self.project.text_clips:
            self.error('Import a video or audio file first / මුලින් Video හෝ Audio එකතු කරන්න')
            return
        path, _ = QFileDialog.getSaveFileName(self, 'Export MP4 — choose a new filename', str(Path.home() / 'Videos' / f'{APP_NAME}.mp4'), 'MP4 (*.mp4)')
        if path:
            self.start_render(path if path.lower().endswith('.mp4') else path+'.mp4', False)

    def set_range(self, start, end):
        start=round(start*self.project.fps)/self.project.fps
        end=round(end*self.project.fps)/self.project.fps
        for spin,value in ((self.range_start,start),(self.range_end,end)):
            spin.blockSignals(True)
            spin.setValue(value)
            spin.blockSignals(False)
        self.range_values_changed()

    def update_scope_limits(self,clear=False):
        kind='project' if self.scope_all.isChecked() else self.scope_kind
        index=self.scope_index
        start,end=0,self.project.video_duration
        if kind=='audio':
            if 0<=index<len(self.project.audio_clips):
                clip=self.project.audio_clips[index]
                start,end=clip.at,clip.at+clip.duration
            else:
                start,end=0,0
        elif kind=='video' and 0<=index<len(self.project.clips):
            start=sum(c.duration for c in self.project.clips[:index])
            end=start+self.project.clips[index].duration
        self.timeline.range_scope=kind
        self.timeline.range_index=index
        self.timeline.range_limits=(start,end)
        self.scope_label.setText(self.t('All tracks','සියලු tracks') if kind=='project' else (f'Audio {index+1}' if kind=='audio' else 'Video'))
        for spin in (self.range_start,self.range_end):
            spin.blockSignals(True)
            spin.setRange(start,end)
            if clear:
                spin.setValue(start)
            spin.blockSignals(False)
        self.range_values_changed()

    def selection_project(self):
        start,end=self.selected_bounds() or (0,0)
        if self.scope_all.isChecked():
            return self.project.extract_range(start,end)
        kind,index=self.scope_kind,self.scope_index
        if kind=='video' and index<0:
            result=self.project.extract_range(start,end)
            result.audio_clips=[]
            result.text_clips=[]
            result.title=''
            return result
        piece=self.project.selected_piece(kind,index,start,end)
        if kind=='audio':
            return Project([],width=self.project.width,height=self.project.height,fps=self.project.fps,audio_clips=[replace(piece,at=0)])
        return Project([piece],width=self.project.width,height=self.project.height,fps=self.project.fps)

    def keep_piece(self):
        if self.job or self.scope_all.isChecked() or not self.selected_bounds():
            return
        try:
            piece=self.project.selected_piece(self.scope_kind,self.scope_index,*self.selected_bounds())
            self.checkpoint()
            entries=self.project.audio_clips if self.scope_kind=='audio' else self.project.clips
            entries[self.scope_index]=piece
            self.active_kind=self.scope_kind
            self.refresh(self.scope_index)
            self.set_range(piece.at if self.scope_kind=='audio' else 0,piece.at if self.scope_kind=='audio' else 0)
        except (ValueError,IndexError) as error:
            self.error(error)

    def export_audio(self):
        if self.job:
            return
        row=self.audio_clips.currentRow()
        if row<0:
            self.error(self.t('Select an audio clip first','මුලින් Audio clip එකක් තෝරන්න'))
            return
        try:
            clip=self.project.audio_clips[row]
            if self.scope_kind=='audio' and self.scope_index==row and self.selected_bounds() and not self.scope_all.isChecked():
                clip=self.project.selected_piece('audio',row,*self.selected_bounds())
            path,_=QFileDialog.getSaveFileName(self,self.t('Export audio','Audio Export කරන්න'),'audio.wav','WAV (*.wav)')
            if not path:
                return
            if not path.lower().endswith('.wav'):
                path+='.wav'
            job=AudioExportJob(clip,path)
            job.completed.connect(lambda target:QMessageBox.information(self,self.t('Audio exported','Audio Export කළා'),target))
            self.invalidate_preview()
            self.launch_job(job)
        except (ValueError,IndexError) as error:
            self.error(error)

    def range_values_changed(self):
        start,end=self.range_start.value(),self.range_end.value()
        self.timeline.set_range(start,end)
        valid=round(end*self.project.fps)>round(start*self.project.fps)
        bounds=(start,end) if valid else None
        if self.preview_mode in ('project','source') and self.render_bounds!=bounds:
            self.invalidate_preview()
        self.range_export.setEnabled(valid)
        self.range_load.setEnabled(valid)
        self.range_keep.setEnabled(valid and not self.scope_all.isChecked() and self.scope_index>=0)
        self.range_info.setText(self.t(f'Selected: {max(0,end-start):.3f} s',f'තෝරාගත් කාලය: {max(0,end-start):.3f} s'))
        self.update_clip_tools()

    def selected_bounds(self):
        start,end=self.range_start.value(),self.range_end.value()
        return (start,end) if round(end*self.project.fps)>round(start*self.project.fps) else None

    def range_finished(self):
        self.range_mode.setChecked(False)
        bounds=self.selected_bounds()
        if bounds:
            self.set_playhead(bounds[0])
            self.statusBar().showMessage(self.t('Adjust the selection, then click Load selected area when ready','කොටස නිවැරදිව තෝරා අවසන් වූ පසු Load selected area ඔබන්න'))

    def load_selected_area(self):
        if self.selected_bounds() and not self.job:
            self.preview()

    def export_range(self):
        if self.job:
            return
        if self.scope_kind=='audio' and not self.scope_all.isChecked():
            self.export_audio()
            return
        self.change_title()
        try:
            selection=self.selection_project()
            path,_=QFileDialog.getSaveFileName(self,self.t('Export selected range','තෝරාගත් කොටස Export කරන්න'),'selected-range.mp4','MP4 (*.mp4)')
            if not path:
                return
            if not path.lower().endswith('.mp4'):
                path+='.mp4'
            self.invalidate_preview()
            job=RenderJob(selection,path,False)
            job.completed.connect(lambda target:self.render_completed(target,False))
            self.launch_job(job)
        except Exception as error:
            self.error(error)

    def export_parts(self, selected):
        if self.job:
            return
        row=self.clips.currentRow()
        if not self.project.clips or (selected and (self.active_kind!='video' or row<0)):
            self.error(self.t('Select a video clip first','මුලින් Video clip එකක් තෝරන්න'))
            return
        folder=QFileDialog.getExistingDirectory(self,self.t('Choose folder for separate video clips','වෙන වෙනම clips Save කිරීමට folder එක තෝරන්න'))
        if not folder:
            return
        self.change_title()
        try:
            plan=plan_parts(self.project,folder,[row] if selected else None)
            if any(target.exists() for _,target in plan):
                raise ValueError('A part filename already exists; choose a different folder')
            self.invalidate_preview()
            job=PartsJob(plan)
            job.completed.connect(lambda paths:QMessageBox.information(self,self.t('Clips exported','Clips Export කළා'),paths))
            self.launch_job(job)
        except Exception as error:
            self.error(error)

    def start_render(self, path, preview):
        if not self.project.clips and not self.project.audio_clips and not self.project.text_clips:
            self.error('Import video or audio first / මුලින් Video හෝ Audio එකතු කරන්න')
            return
        self.change_title()
        bounds=self.selected_bounds() if preview else None
        try:
            project=self.selection_project() if bounds else self.project
        except ValueError as error:
            self.error(error)
            return
        self.invalidate_preview()
        self.render_bounds=bounds
        job = RenderJob(project, path, preview,self.segment_cache,int(self.quality.currentText()[:-1]))
        job.completed.connect(lambda target: self.render_completed(target, preview))
        self.launch_job(job)

    def launch_job(self, job):
        self.job=job
        self.job.progress.connect(self.render_progress)
        self.job.failed.connect(self.error)
        self.job.finished.connect(self.render_finished)
        self.started = time.monotonic()
        self.editor.setEnabled(False)
        self.timeline_scroll.setEnabled(False)
        self.timecode.setEnabled(False)
        self.split_button.setEnabled(False)
        self.range_tools.setEnabled(False)
        self.clip_tools.setEnabled(False)
        for button, *_ in self.buttons:
            button.setEnabled(False)
        self.cancel.setEnabled(True)
        self.progress.setValue(0)
        self.job.start()

    def render_progress(self, fraction):
        elapsed = time.monotonic()-self.started
        self.progress.setValue(int(fraction*100))
        remaining = elapsed*(1/fraction-1) if fraction > .01 else 0
        self.statusBar().showMessage(f'{fraction:.0%} • elapsed {elapsed:.0f}s • estimated remaining {remaining:.0f}s')

    def render_completed(self, path, preview):
        if preview:
            self.audio.setMuted(False)
            self.preview_mode = 'project'
            self.source_bounds = None
            self.blank_preview.hide()
            self.video.show()
            self.update_preview_label()
            self.player.setSource(QUrl())
            for old in Path(self.cache.name).glob('preview-*.mp4'):
                if str(old) != path:
                    try:
                        old.unlink()
                    except OSError:
                        pass
            self.player.setSource(QUrl.fromLocalFile(path))
            self.player.play()
        else:
            QMessageBox.information(self, self.t('Export completed','Export සම්පූර්ණයි'), self.t(f'MP4 saved:\n{path}',f'MP4 Save කළා:\n{path}'))

    def render_finished(self):
        self.job.deleteLater()
        self.job = None
        self.editor.setEnabled(True)
        self.timeline_scroll.setEnabled(True)
        self.timecode.setEnabled(True)
        self.split_button.setEnabled(True)
        self.range_tools.setEnabled(True)
        self.clip_tools.setEnabled(True)
        for button, *_ in self.buttons:
            button.setEnabled(True)
        self.cancel.setEnabled(False)
        self.update_clip_tools()

    def play(self):
        if self.job or isinstance(QApplication.focusWidget(), QLineEdit):
            return
        if self.selected_bounds() and self.preview_mode!='project':
            self.preview()
            return
        if self.preview_mode=='source' and self.pending_source_position is not None:
            self.source_autoplay = not self.source_autoplay
            return
        if self.player.source().isEmpty():
            self.preview()
        elif self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.source_autoplay=False
            self.player.pause()
        else:
            if self.preview_mode=='project' and self.render_bounds and self.cursor>=self.render_bounds[1]-.001:
                self.range_ended=False
                self.player.setPosition(0)
            if self.preview_mode=='source':
                self.source_autoplay=True
            if self.preview_mode=='source' and self.source_bounds and self.player.position()>=self.source_bounds[1]:
                self.player.setPosition(self.source_bounds[0])
            self.player.play()

    def closeEvent(self, event):
        if self.job:
            self.error('Cancel the render and wait before closing / Render එක නවත්වා රැඳී සිටින්න')
            event.ignore()
        elif self.confirm_discard():
            self.player.setSource(QUrl())
            self.cache.cleanup()
            self.recovery.unlink(missing_ok=True)
            event.accept()
        else:
            event.ignore()


def main():
    app = QApplication.instance() or QApplication([])
    app.setApplicationName(APP_NAME)
    window = Window()
    window.show()
    return app.exec()
