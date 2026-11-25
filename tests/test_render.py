"""Real FFmpeg integration checks; requires requirements.txt dependencies."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import array
import math

try:
    from PySide6.QtWidgets import QApplication
    from dyeditflow.engine import FFMPEG, FLAGS, Renderer, Cancelled, inspect_media
    from dyeditflow.model import Clip, AudioClip, Project
    AVAILABLE = True
except ImportError:
    AVAILABLE = False


@unittest.skipUnless(AVAILABLE, 'Install requirements.txt to test actual rendering')
class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.red = self.root / 'red.mp4'
        self.blue = self.root / 'blue.mp4'
        self.tone = self.root / 'music.wav'
        self.ffmpeg('-f','lavfi','-i','color=red:s=320x180:r=30:d=1', '-f','lavfi','-i','sine=frequency=440:duration=1', '-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-shortest', str(self.red))
        self.ffmpeg('-f','lavfi','-i','color=blue:s=320x180:r=30:d=1', '-c:v','libx264','-pix_fmt','yuv420p',str(self.blue))
        self.ffmpeg('-f','lavfi','-i','sine=frequency=880:duration=1.2','-c:a','pcm_s16le',str(self.tone))

    def ffmpeg(self, *args):
        result = subprocess.run([FFMPEG,'-y','-hide_banner','-loglevel','error',*args],capture_output=True,creationflags=FLAGS,timeout=60)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
        return result.stdout

    def test_render_with_audio_silent_source_unicode_title_and_preview(self):
        project = Project([Clip(str(self.red),0,.8,.5,.1),Clip(str(self.blue),0,.6)],'ආයුබෝවන් • Hello')
        for preview, size in [(False,(1280,720)), (True,(854,480))]:
            with self.subTest(preview=preview):
                destination = self.root / ('preview.mp4' if preview else 'export.mp4')
                progress = []
                Renderer().render(project,destination,progress.append,preview)
                metadata = inspect_media(destination)
                self.assertEqual(metadata['size'],size)
                self.assertTrue(metadata['audio'])
                self.assertAlmostEqual(metadata['duration'],1.4,delta=.15)
                self.assertEqual(progress[-1],1)
                self.ffmpeg('-i',str(destination),'-f','null','-')
                # Decode early/late frames: trim/order survive rendering, above title area.
                for position, color in [(.3,0),(1.1,2)]:
                    pixels = self.ffmpeg('-ss',str(position),'-i',str(destination),'-vf','crop=32:32:0:0','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','pipe:1')
                    means = [sum(pixels[c::3])/len(pixels[c::3]) for c in range(3)]
                    self.assertGreater(means[color],150)
                    self.assertLess(means[(color+1)%3],70)

    def test_cancel_and_existing_target_preserve_files(self):
        project = Project([Clip(str(self.red),0,.8)])
        renderer = Renderer()
        renderer.cancel()
        target = self.root / 'cancel.mp4'
        with self.assertRaises(Cancelled):
            renderer.render(project,target)
        self.assertFalse(target.exists())
        target.write_bytes(b'original')
        with self.assertRaises(ValueError):
            Renderer().render(project,target)
        self.assertEqual(target.read_bytes(),b'original')

    def samples(self, destination):
        raw = self.ffmpeg('-i',str(destination),'-vn','-ac','1','-ar','48000','-f','s16le','pipe:1')
        samples = array.array('h')
        samples.frombytes(raw)
        return samples

    def rms(self, samples, start, end):
        values = samples[round(start*48000):round(end*48000)]
        self.assertTrue(values)
        return math.sqrt(sum(v*v for v in values)/len(values))

    def test_audio_only_delay_trim_volume_and_preview_export_parity(self):
        for preview in (False, True):
            with self.subTest(preview=preview):
                project = Project([], 'Music / සිංහල', audio_clips=[AudioClip(str(self.tone),.1,.9,.5,.05,.3)])
                output = self.root / f'audio-{preview}.mp4'
                Renderer().render(project,output,preview=preview)
                self.assertAlmostEqual(inspect_media(output)['duration'],1.1,delta=.06)
                samples = self.samples(output)
                self.assertLess(self.rms(samples,.05,.2),5)
                self.assertGreater(self.rms(samples,.45,.65),1000)
                self.assertLess(self.rms(samples,.45,.65),2000)
                self.assertLess(self.rms(samples,1.08,1.1),self.rms(samples,.5,.6))

    def test_music_mixes_original_audio_and_extends_video(self):
        project = Project([Clip(str(self.red),0,.6)], audio_clips=[AudioClip(str(self.tone),0,.9,.5,0,.3),AudioClip(str(self.tone),0,.2,0,0,0)])
        output = self.root / 'mixed.mp4'
        Renderer().render(project,output)
        self.assertAlmostEqual(inspect_media(output)['duration'],1.2,delta=.06)
        samples = self.samples(output)
        # Both original 440 Hz and added 880 Hz must be present during overlap.
        window = samples[round(.4*48000):round(.5*48000)]
        def energy(freq):
            real = sum(v*math.cos(2*math.pi*freq*i/48000) for i,v in enumerate(window))
            imag = sum(v*math.sin(2*math.pi*freq*i/48000) for i,v in enumerate(window))
            return math.hypot(real,imag)/len(window)
        self.assertGreater(energy(440),1000)
        self.assertGreater(energy(880),500)
        self.assertGreater(self.rms(samples,.85,1),1000)
        pixels = self.ffmpeg('-ss','1','-i',str(output),'-frames:v','1','-vf','scale=1:1','-f','rawvideo','-pix_fmt','rgb24','pipe:1')
        self.assertTrue(pixels)
        self.assertLess(max(pixels),15)

    def test_audio_ui_import_edit_save_and_undo(self):
        from dyeditflow.ui import Window
        from PySide6.QtCore import Qt
        with patch('dyeditflow.ui.QTimer.singleShot'):
            window = Window()
        window.recovery = self.root / 'recovery.dyeproj'
        try:
            window.add_files([str(self.red)])
            window.add_files([str(self.tone)], 'audio')
            self.assertEqual(window.active_kind,'audio')
            self.assertEqual(window.audio_clips.count(),1)
            self.assertTrue(window.at.isEnabled())
            window.at.setValue(.25)
            window.end.setValue(.8)
            window.volume.setValue(.4)
            window.apply()
            self.assertEqual(window.project.audio_clips[0].at,.25)
            window.undo()
            self.assertEqual(window.project.audio_clips[0].at,0)
            window.redo()
            self.assertEqual(window.project.audio_clips[0].volume,.4)
            filename = self.root / 'saved.dyeproj'
            with patch('dyeditflow.ui.QFileDialog.getSaveFileName',return_value=(str(filename),'')):
                self.assertTrue(window.save())
            self.assertEqual(Project.load(filename),window.project)
            window.select(0)
            self.assertEqual(window.active_kind,'video')
            self.assertFalse(window.at.isEnabled())
            self.assertEqual(window.audio_clips.currentRow(),-1)
        finally:
            window.dirty = False
            window.close()

    def test_import_video_sound_as_independent_audio_and_export(self):
        from dyeditflow.ui import Window
        original=self.red.read_bytes()
        with patch('dyeditflow.ui.QTimer.singleShot'):
            window=Window()
        window.recovery=self.root/'recovery.dyeproj'
        try:
            window.add_files([str(self.blue)])
            with patch('dyeditflow.ui.QFileDialog.getOpenFileNames',return_value=([str(self.red)],'')) as dialog:
                window.import_audio()
                self.assertIn('*.mp4',dialog.call_args.args[3])
            self.assertEqual(len(window.project.clips),1)
            self.assertEqual(len(window.project.audio_clips),1)
            self.assertEqual(window.project.audio_clips[0].path,str(self.red))
            self.assertEqual(window.active_kind,'audio')
            window.start.setValue(.1)
            window.end.setValue(.5)
            window.at.setValue(.2)
            window.volume.setValue(.4)
            window.apply()
            window.project.split('audio',0,.4)
            saved=self.root/'soundtrack.dyeproj'
            window.project.save(saved)
            project=Project.load(saved)
            self.assertEqual(len(project.audio_clips),2)
            wav=self.root/'soundtrack.wav'
            Renderer().render_audio(project.audio_clips[0],wav)
            self.assertAlmostEqual(inspect_media(wav)['duration'],.2,delta=.03)
            output=self.root/'mixed-sound.mp4'
            Renderer().render(project,output)
            samples=array.array('h',self.ffmpeg('-ss','0.25','-i',str(output),'-t','0.15','-vn','-f','s16le','pipe:1'))
            self.assertGreater(max(abs(v) for v in samples),100)
            with patch.object(window,'error') as error:
                window.add_files([str(self.blue)],'audio')
                error.assert_called_once()
            self.assertEqual(len(window.project.audio_clips),2)
            self.assertEqual(self.red.read_bytes(),original)
        finally:
            window.dirty=False
            window.close()

    def test_preview_cache_reuses_segments_but_export_uses_sources(self):
        from dyeditflow.cache import PreviewCache
        cache = PreviewCache(self.root/'cache')
        project = Project([Clip(str(self.red),0,.6),Clip(str(self.blue),0,.6)])
        first = Renderer(cache)
        with patch.object(first,'execute',wraps=first.execute) as execute:
            first.render(project,self.root/'first.mp4',preview=True,preview_height=360)
            self.assertEqual(execute.call_count,3)
        project.title='New title'
        again = Renderer(cache)
        with patch.object(again,'execute',wraps=again.execute) as execute:
            again.render(project,self.root/'again.mp4',preview=True,preview_height=360)
            self.assertEqual(execute.call_count,1)
        self.assertEqual(cache.hits,2)

        self.assertEqual(inspect_media(self.root/'again.mp4')['size'],(640,360))
        export = Renderer(cache)
        with patch.object(export,'execute',wraps=export.execute) as execute:
            export.render(project,self.root/'export.mp4')
            self.assertEqual(execute.call_count,3)
        self.assertEqual(cache.hits,2)

    def test_split_long_source_exports_independent_parts_and_preserves_existing_files(self):
        from dyeditflow.parts import plan_parts, PartsExporter
        long_source=self.root/'long.mp4'
        self.ffmpeg('-i',str(self.red),'-i',str(self.blue),'-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0[v]','-map','[v]','-c:v','libx264',str(long_source))
        before=long_source.read_bytes()
        project=Project([Clip(str(long_source),0,2)])
        project.split('video',0,1)
        plan=plan_parts(project,self.root)
        progress=[]
        exporter=PartsExporter()
        exporter.export(plan,progress.append)
        self.assertEqual(len(exporter.completed),2)
        self.assertEqual(progress[-1],1)
        for index,(part,path) in enumerate(plan):
            self.assertAlmostEqual(inspect_media(path)['duration'],1,delta=.06)
            pixel=self.ffmpeg('-ss','0.4','-i',str(path),'-frames:v','1','-vf','scale=1:1','-f','rawvideo','-pix_fmt','rgb24','pipe:1')
            self.assertGreater(pixel[0 if index==0 else 2],180)
        self.assertEqual(long_source.read_bytes(),before)
        contents=[path.read_bytes() for _,path in plan]
        with self.assertRaises(ValueError):
            PartsExporter().export(plan)
        self.assertEqual([path.read_bytes() for _,path in plan],contents)
        other=self.root/'selected'
        other.mkdir()
        selected=plan_parts(project,other,[1])
        self.assertEqual(selected[0][0].clips[0].start,1)
        cancelled=PartsExporter()
        cancelled.renderer.cancel()
        with self.assertRaises(Cancelled):
            cancelled.export(selected)
        self.assertFalse(selected[0][1].exists())

    def test_detached_audio_preserves_sound_and_text_is_visible_only_in_its_interval(self):
        from dyeditflow.model import TextClip
        project=Project([Clip(str(self.red),0,1)])
        baseline=self.root/'before.mp4'
        Renderer().render(project,baseline)
        before=self.rms(self.samples(baseline),.2,.7)
        project.detach_audio(0)
        project.text_clips=[TextClip('TEST',.3,.6)]
        output=self.root/'detached-text.mp4'
        Renderer().render(project,output)
        after=self.rms(self.samples(output),.2,.7)
        self.assertAlmostEqual(after/before,1,delta=.15)
        levels=[]
        for position in ('0.1','0.4','0.8'):
            pixels=self.ffmpeg('-ss',position,'-i',str(output),'-frames:v','1','-vf','crop=32:32:0:600','-f','rawvideo','-pix_fmt','rgb24','pipe:1')
            levels.append(sum(pixels[0::3])/len(pixels[0::3]))
        self.assertGreater(levels[0],220)
        self.assertLess(levels[1],180)
        self.assertGreater(levels[2],220)

    def test_independent_audio_range_exports_wav_without_video_or_other_sound(self):
        project=Project([Clip(str(self.red),0,1)],audio_clips=[AudioClip(str(self.tone),0,1,at=10)])
        clip=project.selected_piece('audio',0,10.2,10.8)
        target=self.root/'voice.wav'
        Renderer().render_audio(clip,target)
        meta=inspect_media(target)
        self.assertFalse(meta['video'])
        self.assertAlmostEqual(meta['duration'],.6,delta=.01)
        samples=self.samples(target)
        self.assertGreater(self.rms(samples,.1,.4),1000)
        window=samples[4800:9600]
        def energy(freq):
            return math.hypot(sum(v*math.cos(2*math.pi*freq*i/48000) for i,v in enumerate(window)),sum(v*math.sin(2*math.pi*freq*i/48000) for i,v in enumerate(window)))/len(window)
        self.assertGreater(energy(880),1000)
        self.assertLess(energy(440),50)
        before=target.read_bytes()
        with self.assertRaises(ValueError):
            Renderer().render_audio(clip,target)
        self.assertEqual(target.read_bytes(),before)

    def test_portrait_bars_preserve_video_with_preview_export_geometry_and_cache_invalidation(self):
        from dyeditflow.cache import PreviewCache
        project=Project([Clip(str(self.red),0,.6)],width=720,height=1280)
        project.frame.enabled=True
        project.frame.top_color='#ffffff'
        project.frame.bottom_color='#00ff00'
        cache=PreviewCache(self.root/'frames-cache')
        for preview,height in ((False,1280),(True,480)):
            path=self.root/f'framed-{preview}.mp4'
            Renderer(cache).render(project,path,preview=preview)
            width=inspect_media(path)['size'][0]
            for location,expected in [('top',(255,255,255)),('center',(255,0,0)),('bottom',(0,255,0))]:
                top,bottom,content=project.frame.geometry(height)
                y={'top':20,'center':top+content//2,'bottom':height-20}[location]
                pixels=self.ffmpeg('-ss','0.2','-i',str(path),'-vf',f'crop=4:4:{width//2}:{y}','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','pipe:1')
                channels=[sum(pixels[c::3])/len(pixels[c::3]) for c in range(3)]
                for actual,wanted in zip(channels,expected):
                    self.assertAlmostEqual(actual,wanted,delta=20)
        project.frame.top=15
        before=cache.hits
        Renderer(cache).render(project,self.root/'geometry-changed.mp4',preview=True)
        self.assertEqual(cache.hits,before)

    def test_muted_audio_and_video_export_silence_without_removing_picture(self):
        project=Project([Clip(str(self.red),0,.8,muted=True)], audio_clips=[AudioClip(str(self.tone),0,.8,muted=True)])
        output=self.root/'muted.mp4'
        Renderer().render(project,output)
        self.assertLess(self.rms(self.samples(output),.1,.6),2)
        self.assertTrue(inspect_media(output)['video'])
        project.audio_clips[0].muted=False
        restored=self.root/'unmuted.mp4'
        Renderer().render(project,restored)
        self.assertGreater(self.rms(self.samples(restored),.1,.6),1000)

    def test_export_selected_range_contains_correct_video_and_added_music(self):
        project=Project([Clip(str(self.red),0,1),Clip(str(self.blue),0,1)],audio_clips=[AudioClip(str(self.tone),0,1,at=.5)])
        selection=project.extract_range(.5,1.5)
        target=self.root/'range.mp4'
        Renderer().render(selection,target)
        self.assertAlmostEqual(inspect_media(target)['duration'],1,delta=.06)
        for position,channel in [('0.2',0),('0.8',2)]:
            pixels=self.ffmpeg('-ss',position,'-i',str(target),'-frames:v','1','-vf','scale=1:1','-f','rawvideo','-pix_fmt','rgb24','pipe:1')
            self.assertGreater(pixels[channel],180)
        self.assertGreater(self.rms(self.samples(target),.7,.85),1000)

    def test_timeline_seek_decodes_paused_frames_across_two_real_sources(self):
        from dyeditflow.ui import Window
        from PySide6.QtMultimedia import QVideoSink, QMediaPlayer
        from PySide6.QtTest import QTest
        import time
        with patch('dyeditflow.ui.QTimer.singleShot'):
            window=Window()
        window.recovery=self.root/'seek-recovery.dyeproj'
        sink=QVideoSink()
        window.player.setVideoSink(sink)
        vp9=self.root/'vp9.webm'
        self.ffmpeg('-i',str(self.red),'-an','-c:v','libvpx-vp9','-deadline','realtime','-cpu-used','8',str(vp9))
        window.project=Project([Clip(str(self.red),.1,.9),Clip(str(self.blue),.1,.9),Clip(str(vp9),.1,.9)])
        window.refresh()
        frames=[]
        sink.videoFrameChanged.connect(lambda frame:frames.append(frame.toImage()) if frame.isValid() else None)
        try:
            for position,channel in [(.3,'red'),(.5,'red'),(.2,'red'),(1.1,'blue'),(.2,'red'),(1.9,'red')]:
                frames.clear()
                window.seek_timeline(position)
                deadline=time.monotonic()+5
                matched=False
                while time.monotonic()<deadline:
                    QTest.qWait(25)
                    for frame in frames:
                        if not frame.isNull():
                            color=frame.pixelColor(10,10)
                            if getattr(color,channel)()>180:
                                matched=True
                                break
                    if matched:
                        break
                self.assertTrue(matched,f'No paused {channel} frame at timeline {position}; player error: {window.player.errorString()}')
                self.assertEqual(window.player.playbackState(),QMediaPlayer.PlaybackState.PausedState)
                QTest.qWait(200)
                self.assertAlmostEqual(window.cursor,position,delta=.04)
                expected=position-math.floor(position/.8)*.8+.1
                self.assertAlmostEqual(window.player.position()/1000,expected,delta=.06)
        finally:
            window.dirty=False
            window.close()


if __name__ == '__main__':
    unittest.main()
