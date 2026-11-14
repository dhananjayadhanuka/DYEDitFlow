import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from dyeditflow.model import Clip, AudioClip, Project
from dyeditflow.cache import PreviewCache
from dyeditflow.timeline import Timeline


class EditingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.source = self.root/'source.mp4'
        self.source.write_bytes(b'unchanged source')

    def test_video_audio_split_preserves_coverage_and_alignment(self):
        project = Project([Clip(str(self.source),2,6)],audio_clips=[AudioClip(str(self.source),1,4,.5,0,2)])
        project.split('video',0,1.5)
        self.assertEqual([(c.start,c.end) for c in project.clips],[(2,3.5),(3.5,6)])
        project.split('audio',0,3)
        self.assertEqual([(c.start,c.end,c.at) for c in project.audio_clips],[(1,2,2),(2,4,3)])
        self.assertEqual(project.duration,5)
        saved = self.root/'split.dyeproj'
        project.save(saved)
        self.assertEqual(Project.load(saved),project)
        self.assertEqual(self.source.read_bytes(),b'unchanged source')

    def test_invalid_split_leaves_project_unchanged(self):
        for position,fade in [(0,0),(4,0),(-1,0),(1,.2)]:
            project = Project([Clip(str(self.source),0,4,fade=fade)])
            before = repr(project)
            with self.subTest(position=position,fade=fade),self.assertRaises(ValueError):
                project.split('video',0,position)
            self.assertEqual(repr(project),before)

    def test_cache_changes_with_media_or_settings_and_respects_limit(self):
        cache = PreviewCache(self.root/'cache',limit=20)
        clip = Clip(str(self.source),0,2)
        key = cache.key(clip,854,480,30,'engine')
        self.assertNotEqual(key,cache.key(clip,640,360,30,'engine'))
        self.source.write_bytes(b'changed source content')
        self.assertNotEqual(key,cache.key(clip,854,480,30,'engine'))
        self.source.write_bytes(b'123456789012345')
        cache.store('a',self.source)
        cache.store('b',self.source)
        self.assertLessEqual(sum(p.stat().st_size for p in cache.root.glob('*.mp4')),20)
        self.assertFalse(cache.restore('a',self.root/'miss'))
        self.assertTrue(cache.restore('b',self.root/'restored'))
        self.assertEqual((self.root/'restored').read_bytes(),self.source.read_bytes())
        cache.clear()
        self.assertEqual(list(cache.root.glob('*.mp4')),[])

    def test_timeline_ruler_select_and_drag(self):
        timeline = Timeline()
        project = Project([Clip(str(self.source),0,2),Clip(str(self.source),2,4)],audio_clips=[AudioClip(str(self.source),0,1,at=.5)])
        timeline.set_project(project,('video',0))
        self.assertFalse(timeline.grab().isNull())
        moves, selected, seeks = [],[],[]
        timeline.audio_moved.connect(lambda *v:moves.append(v))
        timeline.selected.connect(lambda *v:selected.append(v))
        timeline.seeked.connect(seeks.append)
        QTest.mouseClick(timeline,Qt.MouseButton.LeftButton,pos=QPoint(150,10))
        self.assertEqual(seeks,[1])
        QTest.mousePress(timeline,Qt.MouseButton.LeftButton,pos=QPoint(140,90))
        QTest.mouseRelease(timeline,Qt.MouseButton.LeftButton,pos=QPoint(190,90))
        self.assertEqual(selected,[('audio',0)])
        self.assertEqual(moves,[(0,1.5)])
        video_moves=[]
        timeline.video_moved.connect(lambda *v:video_moves.append(v))
        QTest.mousePress(timeline,Qt.MouseButton.LeftButton,pos=QPoint(150,45))
        QTest.mouseRelease(timeline,Qt.MouseButton.LeftButton,pos=QPoint(290,45))
        self.assertEqual(video_moves,[(0,1)])
        timeline.close()

    def test_window_split_undo_drag_and_source_bounds(self):
        from dyeditflow.ui import Window
        from PySide6.QtMultimedia import QMediaPlayer
        with patch('dyeditflow.ui.QTimer.singleShot'):
            window = Window()
        window.recovery = self.root/'recovery.dyeproj'
        try:
            window.project = Project([Clip(str(self.source),2,6)],audio_clips=[AudioClip(str(self.source),0,1)])
            window.refresh()
            window.seek_timeline(1.5)
            window.split_clip()
            self.assertEqual(len(window.project.clips),2)
            window.undo()
            self.assertEqual(len(window.project.clips),1)
            window.redo()
            self.assertEqual(len(window.project.clips),2)
            window.move_audio(0,2)
            self.assertEqual(window.project.audio_clips[0].at,2)
            window.undo()
            self.assertEqual(window.project.audio_clips[0].at,0)
            window.timeline_select('video',0)
            original_player = window.player
            window.player = Mock()
            window.source_preview()
            self.assertEqual(window.source_bounds,(2000,3500))
            window.source_loaded(QMediaPlayer.MediaStatus.LoadedMedia)
            window.player.setPosition.assert_called_with(2000)
            window.position_changed(3500)
            window.player.pause.assert_called()
            self.assertEqual(window.cursor,1.5)
            window.player = original_player
        finally:
            window.dirty=False
            window.close()
