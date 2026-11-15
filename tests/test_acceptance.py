"""Additional release-readiness checks using generated media only."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from unittest.mock import patch
import subprocess
import tempfile
import threading
import time
import unittest
from PySide6.QtWidgets import QApplication,QMessageBox
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from dyeditflow.model import Clip,AudioClip,TextClip,Project
from dyeditflow.engine import FFMPEG,FLAGS,Renderer,Cancelled,inspect_media
from dyeditflow.ui import Window


class AcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()

    def ffmpeg(self,*args):
        result=subprocess.run([FFMPEG,'-y','-v','error',*args],capture_output=True,timeout=90,creationflags=FLAGS)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))

    def window(self):
        with patch('dyeditflow.ui.QTimer.singleShot'):
            window=Window()
        window.recovery=self.root/'recovery.dyeproj'
        def close():
            window.dirty=False
            window.close()
        self.addCleanup(close)
        return window

    def test_cancel_active_1080p_render_preserves_source_and_removes_partial_output(self):
        source=self.root/'long source.mp4'
        self.ffmpeg('-f','lavfi','-i','color=navy:s=320x180:r=30:d=120','-c:v','libx264','-preset','ultrafast',str(source))
        before=source.read_bytes()
        target=self.root/'cancelled.mp4'
        renderer=Renderer()
        errors=[]
        active=threading.Event()
        def worker():
            try:
                renderer.render(Project([Clip(str(source),0,120)],width=1920,height=1080),target,lambda value:active.set())
            except Exception as error:
                errors.append(error)
        thread=threading.Thread(target=worker)
        thread.start()
        try:
            self.assertTrue(active.wait(20),'No encode progress received')
            renderer.cancel()
            thread.join(10)
            self.assertFalse(thread.is_alive(),'Cancellation did not complete within ten seconds')
            self.assertTrue(errors)
            self.assertIsInstance(errors[0],Cancelled)
            self.assertFalse(target.exists())
            self.assertEqual(list(self.root.glob('dyedit-*')),[])
            self.assertEqual(source.read_bytes(),before)
        finally:
            renderer.cancel()
            thread.join(20)

    def test_format_import_and_malformed_media_rejection(self):
        for suffix,codec in [('mp4','libx264'),('mov','libx264'),('mkv','libx264'),('avi','mpeg4'),('webm','libvpx-vp9')]:
            with self.subTest(format=suffix):
                path=self.root/f'සිංහල sample.{suffix}'
                self.ffmpeg('-f','lavfi','-i','color=red:s=320x180:r=24:d=0.5','-c:v',codec,str(path))
                meta=inspect_media(path)
                self.assertTrue(meta['video'])
                self.assertAlmostEqual(meta['duration'],.5,delta=.08)
        for suffix,codec in [('mp3','libmp3lame'),('wav','pcm_s16le'),('m4a','aac'),('aac','aac')]:
            with self.subTest(format=suffix):
                path=self.root/f'audio.{suffix}'
                self.ffmpeg('-f','lavfi','-i','sine=frequency=440:duration=0.5','-c:a',codec,str(path))
                self.assertTrue(inspect_media(path)['audio'])
        bad=self.root/'bad.mp4'
        bad.write_bytes(b'not a video')
        with self.assertRaises(ValueError):
            inspect_media(bad)

    def test_autosave_recovery_and_text_delete_shortcut(self):
        source=self.root/'source.mp4'
        source.write_bytes(b'model test source')
        window=self.window()
        window.project=Project([Clip(str(source),0,5)],text_clips=[TextClip('Caption',1,3)])
        window.refresh()
        window.dirty=True
        window.autosave()
        self.assertEqual(Project.load(window.recovery),window.project)
        window.project=Project([])
        with patch('dyeditflow.ui.QMessageBox.question',return_value=QMessageBox.StandardButton.Yes):
            window.offer_recovery()
        self.assertEqual(len(window.project.clips),1)
        window.timeline_select('text',0)
        window.show()
        window.timeline.setFocus()
        self.app.processEvents()
        QTest.keyClick(window.timeline,Qt.Key.Key_Delete)
        self.assertEqual(window.project.text_clips,[])
        self.assertEqual(len(window.project.clips),1)

    def test_caption_typing_space_delete_and_undo_do_not_edit_media(self):
        source=self.root/'source.mp4'
        source.write_bytes(b'model test source')
        window=self.window()
        window.project=Project([Clip(str(source),0,5)])
        window.refresh()
        window.show_design()
        window.design.sections.setCurrentIndex(1)
        window.show()
        window.design.content.setFocus()
        self.app.processEvents()
        with patch.object(window,'preview') as preview:
            QTest.keyClicks(window.design.content,'ABC DEF')
            QTest.keyClick(window.design.content,Qt.Key.Key_Backspace)
            self.assertEqual(window.design.content.toPlainText(),'ABC DE')
            QTest.keyClick(window.design.content,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
            self.assertEqual(window.design.content.toPlainText(),'ABC DEF')
            self.assertEqual(len(window.project.clips),1)
            preview.assert_not_called()

    def test_many_short_cuts_preserve_video_order_through_the_end(self):
        sources=[]
        for color in ('red','blue'):
            path=self.root/f'{color}.mp4'
            self.ffmpeg('-f','lavfi','-i',f'color={color}:s=320x180:r=30:d=1','-f','lavfi','-i','sine=frequency=440:duration=1','-c:v','libx264','-c:a','aac','-shortest',str(path))
            sources.append(path)
        project=Project([Clip(str(sources[i%2]),0,.2) for i in range(12)])
        target=self.root/'many-cuts.mp4'
        Renderer().render(project,target)
        self.assertAlmostEqual(inspect_media(target)['duration'],2.4,delta=.05)
        for i in range(12):
            with self.subTest(cut=i):
                result=subprocess.run([FFMPEG,'-v','error','-ss',str(.1+i*.2),'-i',str(target),'-vf','crop=4:4:0:0','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],capture_output=True,timeout=20,creationflags=FLAGS)
                self.assertEqual(result.returncode,0)
                self.assertTrue(result.stdout)
                channel=0 if i%2==0 else 2
                self.assertGreater(sum(result.stdout[channel::3])/len(result.stdout[channel::3]),180)


if __name__=='__main__':
    unittest.main()
