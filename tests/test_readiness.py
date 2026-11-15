"""Bounded completion/recovery tests, not clean-machine certification."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from unittest.mock import patch
import hashlib
import json
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from PySide6.QtWidgets import QApplication
from dyeditflow.model import Clip,Project,TextClip
from dyeditflow.engine import FFMPEG,FLAGS,Renderer,inspect_media


class ReadinessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()

    def ffmpeg(self,*args):
        result=subprocess.run([FFMPEG,'-y','-v','error',*args],capture_output=True,timeout=180,creationflags=FLAGS)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
        return result.stdout

    def test_complete_60_second_1080p_export_decode_and_late_range(self):
        source=self.root/'moving pattern.mp4'
        self.ffmpeg('-f','lavfi','-i','testsrc2=s=640x360:r=30:d=60','-f','lavfi','-i','sine=frequency=440:duration=60','-c:v','libx264','-threads','2','-preset','ultrafast','-c:a','aac','-shortest',str(source))
        digest=hashlib.sha256(source.read_bytes()).hexdigest()
        project=Project([Clip(str(source),0,60)],width=1920,height=1080,text_clips=[TextClip('TND Edit • Test',10,20)])
        project.frame.enabled=True
        project.frame.top=20
        project.frame.bottom=20
        project.frame.top_text='Completed export test'
        target=self.root/'full.mp4'
        renderer=Renderer()
        errors=[]
        progress=[]
        def render():
            try: renderer.render(project,target,progress.append)
            except Exception as error: errors.append(error)
        started=time.monotonic()
        worker=threading.Thread(target=render)
        worker.start()
        try:
            worker.join(180)
            if worker.is_alive():
                renderer.cancel()
                worker.join(15)
                self.fail('The synthetic full export exceeded the 180-second test deadline')
            self.assertEqual(errors,[])
            self.assertEqual(progress[-1],1)
            metadata=inspect_media(target)
            self.assertEqual(metadata['size'],(1920,1080))
            self.assertTrue(metadata['audio'])
            self.assertAlmostEqual(metadata['duration'],60,delta=.06)
            decoded=self.ffmpeg('-i',str(target),'-map','0:v:0','-progress','pipe:1','-f','null','-').decode()
            frames=[int(line.split('=')[1]) for line in decoded.splitlines() if line.startswith('frame=')]
            self.assertAlmostEqual(frames[-1],1800,delta=1)
            filename=self.root/'saved.dyeproj'
            project.save(filename)
            restored=Project.load(filename)
            Renderer().render(restored.extract_range(50,52),self.root/'late.mp4',preview=True)
            self.assertAlmostEqual(inspect_media(self.root/'late.mp4')['duration'],2,delta=.06)
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),digest)
            print('\nREADINESS_METRIC '+json.dumps({'synthetic_source_seconds':60,'export':'1920x1080@30','export_decode_range_elapsed_seconds':round(time.monotonic()-started,3),'output_bytes':target.stat().st_size,'decoded_frames':frames[-1]}),flush=True)
        finally:
            renderer.cancel()
            worker.join(20)

    def test_recovery_snapshot_survives_actual_app_process_termination(self):
        source=self.root/'source.mp4'
        source.write_bytes(b'non-media model fixture')
        recovery=self.root/'recovery.dyeproj'
        ready=self.root/'ready'
        code='''
import sys,time
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from dyeditflow.ui import Window
from dyeditflow.model import Clip,Project,TextClip
app=QApplication([])
with patch('dyeditflow.ui.QTimer.singleShot'): window=Window()
window.recovery=Path(sys.argv[2])
window.project=Project([Clip(sys.argv[1],0,3)],text_clips=[TextClip('සිංහල recovery',0,2)])
window.dirty=True
window.autosave()
Path(sys.argv[3]).write_text('ready')
while True: time.sleep(1)
'''
        with (self.root/'child.log').open('wb') as log:
            child=subprocess.Popen([sys.executable,'-c',code,str(source),str(recovery),str(ready)],stdout=log,stderr=log,creationflags=FLAGS)
            try:
                deadline=time.monotonic()+20
                while not ready.exists() and child.poll() is None and time.monotonic()<deadline:
                    time.sleep(.05)
                self.assertTrue(ready.exists(),'Child app did not produce an autosave snapshot')
                child.kill()
                child.wait(timeout=10)
                loaded=Project.load(recovery)
                self.assertEqual(loaded.text_clips[0].text,'සිංහල recovery')
                self.assertEqual(loaded.clips[0].path,str(source))
                self.assertEqual(source.read_bytes(),b'non-media model fixture')
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=10)

    def test_failed_atomic_replace_preserves_prior_project_and_cleans_temp(self):
        source=self.root/'source.mp4'
        source.write_bytes(b'source')
        saved=self.root/'atomic.dyeproj'
        project=Project([Clip(str(source),0,2)],'Original')
        project.save(saved)
        original=saved.read_bytes()
        project.title='Updated'
        with patch('dyeditflow.model.os.replace',side_effect=PermissionError('simulated replace failure')):
            with self.assertRaises(PermissionError):
                project.save(saved)
        self.assertEqual(saved.read_bytes(),original)
        self.assertEqual(Project.load(saved).title,'Original')
        self.assertEqual(list(self.root.glob('*.tmp')),[])


if __name__=='__main__': unittest.main()
