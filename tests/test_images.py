import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from PySide6.QtGui import QImage, QColor
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from dyeditflow.timeline import Timeline
from PySide6.QtWidgets import QApplication
from dyeditflow.engine import Renderer, inspect_media, FFMPEG, FLAGS
from dyeditflow.model import Clip, AudioClip, Project
from dyeditflow.ui import Window


class ImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.red = self.root/'red.png'
        self.blue = self.root/'blue.jpg'
        for path, color in [(self.red,'red'),(self.blue,'blue')]:
            image = QImage(240, 180, QImage.Format.Format_RGB32)
            image.fill(QColor(color))
            self.assertTrue(image.save(str(path)))

    def ffmpeg(self, *args):
        result = subprocess.run([FFMPEG,'-v','error','-nostdin',*args],capture_output=True,timeout=90,creationflags=FLAGS)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
        return result.stdout

    def test_slideshow_music_order_duration_range_and_sources(self):
        originals = [p.read_bytes() for p in (self.red,self.blue)]
        tone = self.root/'music.wav'
        self.ffmpeg('-f','lavfi','-i','sine=frequency=880:duration=1.5',str(tone))
        project = Project([Clip(str(self.red),0,.6),Clip(str(self.blue),0,.6)], audio_clips=[AudioClip(str(tone),0,1.2)])
        project.split('video',0,.3)
        saved = self.root/'images.dyeproj'
        project.save(saved)
        project = Project.load(saved)
        output = self.root/'slideshow.mp4'
        Renderer().render(project,output)
        meta = inspect_media(output)
        self.assertAlmostEqual(meta['duration'],1.2,delta=.12)
        self.assertTrue(meta['audio'])
        for t, channel in [(.2,0),(.85,2)]:
            pixels = self.ffmpeg('-ss',str(t),'-i',str(output),'-vf','crop=32:32:400:300','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','pipe:1')
            self.assertTrue(pixels)
            means = [sum(pixels[c::3])/len(pixels[c::3]) for c in range(3)]
            self.assertGreater(means[channel],180)
            self.assertLess(means[(channel+1)%3],60)
        pcm = self.ffmpeg('-i',str(output),'-vn','-f','s16le','pipe:1')
        import array
        samples = array.array('h',pcm)
        self.assertGreater(max(abs(v) for v in samples),1000)
        selected = project.extract_range(.4,1.0)
        Renderer().render(selected,self.root/'range.mp4',preview=True)
        self.assertAlmostEqual(inspect_media(self.root/'range.mp4')['duration'],.6,delta=.12)
        self.assertEqual(originals,[p.read_bytes() for p in (self.red,self.blue)])

    def test_import_adjust_duration_static_seek_undo_and_corrupt_image(self):
        with patch('dyeditflow.ui.QTimer.singleShot'):
            window = Window()
        window.recovery=self.root/"test-recovery.dyeproj"
        try:
            with patch.object(window,'error') as error:
                window.add_files([str(self.red),str(self.blue)])
                self.assertEqual([c.duration for c in window.project.clips],[5,5])
                window.clips.setCurrentRow(0)
                window.start.setValue(0)
                window.end.setValue(8)
                window.apply()
                self.assertEqual(window.project.clips[0].duration,8)
                window.seek_timeline(2)
                self.assertEqual(window.preview_mode,'image')
                window.position_changed(0)
                self.assertEqual(window.cursor,2)
                self.assertFalse(window.blank_preview.pixmap().isNull())
                window.undo()
                self.assertEqual(window.project.clips[0].duration,5)
                bad = self.root/'bad.png'
                bad.write_bytes(b'not an image')
                window.add_files([str(bad)])
                self.assertEqual(len(window.project.clips),2)
                error.assert_called_once()
        finally:
            window.dirty = False
            window.close()

    def test_mixed_video_and_image_order(self):
        video = self.root/'green.mp4'
        self.ffmpeg('-f','lavfi','-i','color=green:s=320x180:r=30:d=0.3','-c:v','libx264','-pix_fmt','yuv420p',str(video))
        output = self.root/'mixed.mp4'
        Renderer().render(Project([Clip(str(self.red),0,.3),Clip(str(video),0,.3),Clip(str(self.blue),0,.3)]),output,preview=True)
        self.assertAlmostEqual(inspect_media(output)['duration'],.9,delta=.12)
        for t,channel in [(.1,0),(.4,1),(.7,2)]:
            pixels = self.ffmpeg('-ss',str(t),'-i',str(output),'-vf','crop=16:16:400:220','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','pipe:1')
            means=[sum(pixels[c::3])/len(pixels[c::3]) for c in range(3)]
            self.assertGreater(means[channel],100)
            self.assertLess(means[(channel+1)%3],60)

    def test_image_edge_drag_frame_snap_cancel_and_playhead_priority(self):
        project=Project([Clip(str(self.red),0,.2),Clip(str(self.blue),0,.2)])
        timeline=Timeline()
        timeline.set_project(project,('video',0))
        timeline.set_zoom(1200)
        timeline.show()
        self.addCleanup(timeline.close)
        changes=[]
        timeline.image_resized.connect(lambda i,d:changes.append((i,d)))
        y=timeline.ruler+15
        edge=round(next(timeline.rectangles())[2].right())
        timeline.set_position(.2)  # Resize handle wins even at the yellow playhead.
        QTest.mousePress(timeline,Qt.MouseButton.LeftButton,pos=QPoint(edge,y))
        self.assertIsNotNone(timeline.resizing)
        QTest.mouseMove(timeline,QPoint(edge-120,y))
        self.assertEqual(project.clips[0].duration,.2)  # Ghost only until release.
        QTest.mouseRelease(timeline,Qt.MouseButton.LeftButton,pos=QPoint(edge-120,y))
        self.assertEqual(changes,[(0,.1)])
        QTest.mousePress(timeline,Qt.MouseButton.LeftButton,pos=QPoint(edge,y))
        QTest.mouseMove(timeline,QPoint(edge+240,y))
        QTest.keyClick(timeline,Qt.Key.Key_Escape)
        QTest.mouseRelease(timeline,Qt.MouseButton.LeftButton,pos=QPoint(edge+240,y))
        self.assertEqual(len(changes),1)
        QTest.mousePress(timeline,Qt.MouseButton.LeftButton,pos=QPoint(edge,y))
        QTest.mouseRelease(timeline,Qt.MouseButton.LeftButton,pos=QPoint(0,y))
        self.assertEqual(changes[-1],(0,1/30))
        timeline.select_range=True
        self.assertIsNone(timeline.image_edge(QPoint(edge,y)))

    def test_resize_commits_once_undo_save_and_single_frame_export(self):
        with patch('dyeditflow.ui.QTimer.singleShot'):
            window=Window()
        window.recovery=self.root/"test-recovery.dyeproj"
        try:
            window.add_files([str(self.red),str(self.blue)])
            window.resize_image(0,1/30)
            self.assertAlmostEqual(window.project.clips[0].duration,1/30)
            self.assertEqual(window.project.clips[1].duration,5)
            window.undo()
            self.assertEqual(window.project.clips[0].duration,5)
            window.redo()
            window.resize_image(1,2/30)
            target=self.root/'frames.dyeproj'
            window.project.save(target)
            loaded=Project.load(target)
            output=self.root/'animation.mp4'
            Renderer().render(loaded,output)
            pixels=self.ffmpeg('-i',str(output),'-vf','scale=1:1','-f','rawvideo','-pix_fmt','rgb24','pipe:1')
            self.assertEqual(len(pixels),9)  # Exactly three exported frames.
            self.assertGreater(pixels[0],180)
            self.assertGreater(pixels[5],180)
            self.assertGreater(pixels[8],180)
        finally:
            window.dirty=False
            window.close()

    def test_import_images_chooses_one_frame_and_cancel_does_not_import(self):
        with patch('dyeditflow.ui.QTimer.singleShot'):
            window=Window()
        window.recovery=self.root/"test-recovery.dyeproj"
        try:
            with patch('dyeditflow.ui.QFileDialog.getOpenFileNames',return_value=([str(self.red),str(self.blue)],'')), patch('dyeditflow.ui.QInputDialog.getInt',return_value=(1,False)):
                window.import_images()
                self.assertEqual(window.project.clips,[])
            with patch('dyeditflow.ui.QFileDialog.getOpenFileNames',return_value=([str(self.red),str(self.blue)],'')), patch('dyeditflow.ui.QInputDialog.getInt',return_value=(1,True)):
                window.import_images()
                self.assertEqual([c.duration for c in window.project.clips],[1/30,1/30])
        finally:
            window.dirty=False
            window.close()

    def test_audio_import_stays_visible_outside_scrolling_media(self):
        with patch('dyeditflow.ui.QTimer.singleShot'):
            window=Window()
        window.recovery=self.root/"test-recovery.dyeproj"
        try:
            window.resize(1150,760)
            window.show()
            self.app.processEvents()
            self.assertIs(window.audio_import.parentWidget(),window.import_panel)
            self.assertFalse(window.media_scroll.isAncestorOf(window.audio_import))
            for value in (0,window.media_scroll.verticalScrollBar().maximum()):
                window.media_scroll.verticalScrollBar().setValue(value)
                self.app.processEvents()
                self.assertTrue(window.audio_import.isVisible())
                self.assertTrue(window.audio_import.visibleRegion().contains(window.audio_import.rect().center()))
                with patch('dyeditflow.ui.QFileDialog.getOpenFileNames',return_value=([],'')) as dialog:
                    QTest.mouseClick(window.audio_import,Qt.MouseButton.LeftButton)
                    dialog.assert_called_once()
                    self.assertIn('audio',dialog.call_args.args[1].lower())
        finally:
            window.dirty=False
            window.close()

    def test_enlarge_preview_gains_height_and_restores_editing_without_mutation(self):
        with patch('dyeditflow.ui.QTimer.singleShot'):
            window=Window()
        window.recovery=self.root/"test-recovery.dyeproj"
        try:
            window.resize(1366,760)
            window.show()
            window.add_files([str(self.red)])
            window.seek_timeline(1)
            self.app.processEvents()
            original_project=window.project
            original_duration=window.project.duration
            before=window.blank_preview.height()
            window.enlarge_preview.click()
            self.app.processEvents()
            self.assertTrue(window.preview_expanded)
            self.assertGreater(window.blank_preview.height(),before*1.4)
            self.assertFalse(window.timeline_panel.isVisible())
            self.assertFalse(window.media_panel.isVisible())
            self.assertTrue(window.enlarge_preview.isVisible())
            pixmap=window.blank_preview.pixmap()
            self.assertAlmostEqual(pixmap.width()/pixmap.height(),4/3,delta=.02)
            window.restore_preview_action.trigger()
            self.app.processEvents()
            self.assertFalse(window.preview_expanded)
            self.assertTrue(window.timeline_panel.isVisible())
            self.assertTrue(window.media_panel.isVisible())
            self.assertIs(window.project,original_project)
            self.assertEqual(window.project.duration,original_duration)
            old=window.video.height()
            window.workspace_split.setSizes([600,230])
            self.app.processEvents()
            self.assertGreaterEqual(window.video.height(),old)
        finally:
            window.dirty=False
            window.close()

    def test_supported_image_formats(self):
        for extension in ('png','jpg','jpeg','bmp','webp'):
            with self.subTest(extension=extension):
                path = self.root/f'photo.{extension}'
                image = QImage(101,99,QImage.Format.Format_RGB32)
                image.fill(QColor('green'))
                self.assertTrue(image.save(str(path)))
                meta = inspect_media(path)
                self.assertTrue(meta['image'])
                self.assertFalse(meta['audio'])
                self.assertEqual(meta['size'],(101,99))
                Renderer().render(Project([Clip(str(path),2,2.2)]),self.root/f'{extension}.mp4',preview=True)
