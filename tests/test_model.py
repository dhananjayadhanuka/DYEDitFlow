import json
from pathlib import Path
import tempfile
import unittest
from dyeditflow.model import Clip, AudioClip, Project


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.media = self.root / 'සිංහල sample.mp4'
        self.media.write_bytes(b'source is preserved')

    def test_round_trip_unicode_relative_paths_and_source_preservation(self):
        project = Project([Clip(str(self.media), 1, 4, .5, .25)], 'සිංහල title')
        filename = self.root / 'project.dyeproj'
        project.save(filename)
        data = json.loads(filename.read_text(encoding='utf-8'))
        self.assertEqual(data['clips'][0]['path'], self.media.name)
        loaded = Project.load(filename)
        self.assertEqual(loaded, project)
        self.assertEqual(self.media.read_bytes(), b'source is preserved')

    def test_bad_trims_and_nonfinite_values_rejected(self):
        for start, end in [(2, 1), (-1, 2), (0, float('nan')), (0, float('inf'))]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                Clip(str(self.media), start, end).validate()

    def test_missing_media_and_unknown_version_rejected(self):
        filename = self.root / 'project.dyeproj'
        Project([Clip(str(self.media), 0, 1)]).save(filename)
        data = json.loads(filename.read_text(encoding='utf-8'))
        data['version'] = 99
        filename.write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaises(ValueError):
            Project.load(filename)
        with self.assertRaises(ValueError):
            Clip(str(self.root / 'missing.mp4'), 0, 1).validate()

    def test_invalid_save_does_not_destroy_existing_project(self):
        filename = self.root / 'project.dyeproj'
        valid = Project([Clip(str(self.media), 0, 2)])
        valid.save(filename)
        before = filename.read_bytes()
        valid.clips[0].end = -2
        with self.assertRaises(ValueError):
            valid.save(filename)
        self.assertEqual(before, filename.read_bytes())

    def test_audio_round_trip_and_legacy_migration(self):
        project = Project([Clip(str(self.media), 0, 2)], audio_clips=[AudioClip(str(self.media), .2, 3, .4, .1, 1)])
        filename = self.root / 'audio.dyeproj'
        project.save(filename)
        self.assertEqual(Project.load(filename), project)
        self.assertAlmostEqual(project.duration, 3.8)
        legacy = json.loads(filename.read_text(encoding='utf-8'))
        legacy['version'] = 1
        legacy.pop('audio_clips')
        filename.write_text(json.dumps(legacy), encoding='utf-8')
        loaded = Project.load(filename)
        self.assertEqual(loaded.audio_clips, [])
        self.assertEqual(loaded.duration, 2)

    def test_frame_and_font_styles_roundtrip_and_range_copy(self):
        from dyeditflow.model import TextClip
        from dyeditflow.styling import TextStyle
        project=Project([Clip(str(self.media),0,4)])
        project.frame.enabled=True
        project.frame.top_text='DIY HOUSE 😊'
        project.frame.bottom_text='සිංහල caption'
        project.frame.top_color='#123456'
        project.text_clips=[TextClip('Center',1,3,TextStyle(family='Segoe UI',size=48,bold=True,italic=True,color='#aabbcc',position='center'))]
        filename=self.root/'design.dyeproj'
        project.save(filename)
        self.assertEqual(Project.load(filename),project)
        selected=project.extract_range(1,3)
        self.assertEqual(selected.frame,project.frame)
        self.assertEqual(selected.text_clips[0].style,project.text_clips[0].style)
        selected.frame.top_text='Changed'
        self.assertNotEqual(selected.frame.top_text,project.frame.top_text)
        project.frame.top=50
        project.frame.bottom=50
        with self.assertRaises(ValueError):
            project.validate()
        project.frame.top,project.frame.bottom=20,20
        project.frame.top_color='red;movie=bad'
        with self.assertRaises(ValueError):
            project.validate()

    def test_audio_validation_and_source_save_protection(self):
        for at in (-1, float('nan'), float('inf')):
            with self.subTest(at=at), self.assertRaises(ValueError):
                AudioClip(str(self.media), 0, 1, at=at).validate()
        with self.assertRaises(ValueError):
            Project([], audio_clips=[AudioClip(str(self.media), 0, 1)]).save(self.media)
        self.assertEqual(self.media.read_bytes(), b'source is preserved')

    def test_extract_range_spans_clips_and_rebases_trimmed_music_without_mutation(self):
        project=Project([Clip(str(self.media),0,2),Clip(str(self.media),4,6),Clip(str(self.media),8,10)],'Title',audio_clips=[AudioClip(str(self.media),1,5,.5,0,.5,muted=True)])
        before=repr(project)
        selected=project.extract_range(1,5)
        self.assertEqual([(c.start,c.end) for c in selected.clips],[(1,2),(4,6),(8,9)])
        self.assertEqual(selected.duration,4)
        music=selected.audio_clips[0]
        self.assertEqual((music.start,music.end,music.at,music.muted),(1.5,5,0,True))
        self.assertEqual(selected.title,'Title')
        self.assertEqual(repr(project),before)
        for start,end in [(2,2),(-1,2),(0,7),(float('nan'),3)]:
            with self.assertRaises(ValueError):
                project.extract_range(start,end)


if __name__ == '__main__':
    unittest.main()
