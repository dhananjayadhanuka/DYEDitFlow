import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
from PySide6.QtCore import QPoint, Qt, QUrl, QMimeData, QPointF
from PySide6.QtGui import QDropEvent, QDragEnterEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget, QLineEdit, QComboBox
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

    def window(self):
        from dyeditflow.ui import Window
        with patch('dyeditflow.ui.QTimer.singleShot'):
            window=Window()
        window.recovery=self.root/'recovery.dyeproj'
        def cleanup():
            window.dirty=False
            window.close()
        self.addCleanup(cleanup)
        return window

    def test_english_switch_covers_all_widget_text_and_preserves_user_titles(self):
        window=self.window()
        window.project.title='සිංහල user title'
        window.refresh()
        for index in (1,0,1):
            window.lang.setCurrentIndex(index)
        window.preview_mode='source'
        window.update_preview_label()
        self.assertEqual(window.title.text(),'සිංහල user title')
        for widget in window.findChildren(QWidget):
            for name in ('text','title','toolTip','placeholderText'):
                if widget is window.title and name=='text':
                    continue
                if isinstance(widget,QLineEdit) and widget.parent() is window.title:
                    continue
                if hasattr(widget,name):
                    text=getattr(widget,name)()
                    self.assertFalse(any('\u0d80'<=c<='\u0dff' for c in text),(type(widget).__name__,name,text))
        for combo in (window.lang,window.theme):
            for i in range(combo.count()):
                self.assertFalse(any('\u0d80'<=c<='\u0dff' for c in combo.itemText(i)))
        window.checkpoint()
        self.assertNotIn('නැවත',window.statusBar().currentMessage())
        with patch('dyeditflow.ui.QMessageBox.warning') as warning:
            window.error('Import video first / මුලින් Video එකතු කරන්න')
            self.assertEqual(warning.call_args.args[2],'Import video first')

    def test_clicks_seek_across_sources_before_render_and_keep_latest_loading_target(self):
        from PySide6.QtMultimedia import QMediaPlayer
        window=self.window()
        second=self.root/'second.mp4'
        second.write_bytes(b'another source')
        window.project=Project([Clip(str(self.source),2,6),Clip(str(second),10,13)])
        window.refresh()
        original=window.player
        player=Mock()
        source=[QUrl()]
        player.source.side_effect=lambda:source[0]
        player.setSource.side_effect=lambda url:source.__setitem__(0,url)
        player.mediaStatus.return_value=QMediaPlayer.MediaStatus.LoadedMedia
        window.player=player
        try:
            window.seek_timeline(1)
            self.assertEqual(source[0],QUrl.fromLocalFile(str(self.source)))
            self.assertEqual(window.pending_source_position,3000)
            window.source_loaded(QMediaPlayer.MediaStatus.LoadedMedia)
            player.setPosition.assert_called_with(3000)
            player.pause.assert_called()
            window.seek_timeline(5)
            self.assertEqual(source[0],QUrl.fromLocalFile(str(second)))
            self.assertEqual(window.pending_source_position,11000)
            player.mediaStatus.return_value=QMediaPlayer.MediaStatus.LoadingMedia
            window.seek_timeline(6)
            self.assertEqual(window.pending_source_position,12000)
            window.position_changed(10000)
            self.assertEqual(window.cursor,6)
            window.source_loaded(QMediaPlayer.MediaStatus.LoadedMedia)
            player.setPosition.assert_called_with(12000)
            self.assertFalse(window.source_autoplay)
            window.preview_mode='project'
            window.seek_timeline(2)
            player.setPosition.assert_called_with(2000)
        finally:
            window.player=original

    def test_clip_click_seeks_without_reordering_and_preview_click_toggles(self):
        window=self.window()
        window.project=Project([Clip(str(self.source),0,4)])
        window.refresh()
        with patch.object(window,'seek_timeline') as seek:
            # Signal connection references the original method; observe the emitted time directly.
            values=[]
            window.timeline.seeked.connect(values.append)
            QTest.mouseClick(window.timeline,Qt.MouseButton.LeftButton,pos=QPoint(175,45))
            self.assertEqual(values,[1.5])
        original=window.player
        player=Mock()
        player.source.return_value=QUrl.fromLocalFile(str(self.source))
        from PySide6.QtMultimedia import QMediaPlayer
        player.playbackState.return_value=QMediaPlayer.PlaybackState.PlayingState
        window.player=player
        try:
            window.pending_source_position=None
            QTest.mouseClick(window.video,Qt.MouseButton.LeftButton,pos=QPoint(20,20))
            player.pause.assert_called()
            player.playbackState.return_value=QMediaPlayer.PlaybackState.PausedState
            window.preview_mode='project'
            QTest.mouseClick(window.video,Qt.MouseButton.LeftButton,pos=QPoint(20,20))
            player.play.assert_called()
        finally:
            window.player=original

    def test_audio_drop_on_timeline_imports_at_drop_time_and_draws_lane(self):
        window=self.window()
        meta={'duration':2,'audio':True,'video':False}
        mime=QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(self.source))])
        enter=QDragEnterEvent(QPoint(200,90),Qt.DropAction.CopyAction,mime,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
        window.timeline.dragEnterEvent(enter)
        self.assertTrue(enter.isAccepted())
        drop=QDropEvent(QPointF(200,90),Qt.DropAction.CopyAction,mime,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
        with patch('dyeditflow.ui.inspect_media',return_value=meta):
            window.timeline.dropEvent(drop)
        self.assertTrue(drop.isAccepted())
        self.assertEqual(window.project.audio_clips[0].at,2)
        self.assertEqual(window.audio_clips.count(),1)
        self.assertEqual(list(window.timeline.rectangles())[0][0],'audio')
        self.assertFalse(window.timeline.grab().isNull())

    def test_playhead_can_be_dragged_over_clips_without_moving_them(self):
        timeline=Timeline()
        project=Project([Clip(str(self.source),0,5)],audio_clips=[AudioClip(str(self.source),0,5)])
        timeline.set_project(project,('video',0))
        timeline.set_position(1)
        seeks,moves=[],[]
        timeline.seeked.connect(seeks.append)
        timeline.video_moved.connect(lambda *v:moves.append(v))
        QTest.mousePress(timeline,Qt.MouseButton.LeftButton,pos=QPoint(150,45))
        QTest.mouseMove(timeline,QPoint(250,45))
        QTest.mouseRelease(timeline,Qt.MouseButton.LeftButton,pos=QPoint(250,45))
        self.assertEqual(seeks[-1],3)
        self.assertEqual(moves,[])
        self.assertEqual(len(project.clips),1)
        timeline.close()

    def test_mute_text_dialog_and_project_roundtrip(self):
        window=self.window()
        window.project=Project([Clip(str(self.source),0,5)],audio_clips=[AudioClip(str(self.source),0,4)])
        window.refresh()
        window.mute.setChecked(True)
        self.assertTrue(window.project.clips[0].muted)
        self.assertEqual(window.project.clips[0].volume,1)
        window.undo()
        self.assertFalse(window.project.clips[0].muted)
        window.redo()
        self.assertTrue(window.project.clips[0].muted)
        window.timeline_select('audio',0)
        window.mute.setChecked(True)
        with patch('dyeditflow.ui.QInputDialog.getMultiLineText',return_value=('Hello\nසිංහල',True)):
            window.add_text()
        self.assertEqual(window.project.title,'Hello\nසිංහල')
        saved=self.root/'mute-text.dyeproj'
        window.project.save(saved)
        loaded=Project.load(saved)
        self.assertTrue(loaded.clips[0].muted)
        self.assertTrue(loaded.audio_clips[0].muted)
        self.assertEqual(loaded.title,window.project.title)
        window.remove_text()
        self.assertEqual(window.project.title,'')

    def test_repeated_loaded_and_late_zero_do_not_reset_scrubbed_playhead(self):
        from PySide6.QtMultimedia import QMediaPlayer
        window=self.window()
        window.project=Project([Clip(str(self.source),0,60)])
        window.refresh()
        original=window.player
        player=Mock()
        player.source.return_value=QUrl.fromLocalFile(str(self.source))
        player.mediaStatus.return_value=QMediaPlayer.MediaStatus.LoadedMedia
        window.player=player
        try:
            window.preview_mode='source'
            window.seek_timeline(20)
            player.setPosition.assert_called_with(20000)
            count=player.setPosition.call_count
            window.source_loaded(QMediaPlayer.MediaStatus.LoadedMedia)
            window.position_changed(0)
            self.assertEqual(player.setPosition.call_count,count)
            self.assertEqual(window.cursor,20)
            window.seek_timeline(35)
            window.source_loaded(QMediaPlayer.MediaStatus.LoadedMedia)
            window.position_changed(20000)
            self.assertEqual(window.cursor,35)
            self.assertEqual(window.timeline.position,35)
        finally:
            window.player=original

    def test_range_drag_handles_default_english_and_export_wiring(self):
        window=self.window()
        self.assertLessEqual(window.minimumSizeHint().height(),680)
        layout=window.centralWidget().layout()
        self.assertLess(layout.indexOf(window.range_tools_scroll),layout.indexOf(window.timeline_scroll))
        self.assertEqual(window.language,'en')
        self.assertEqual(window.lang.currentText(),'English')
        window.project=Project([Clip(str(self.source),0,10)])
        window.refresh()
        window.range_mode.setChecked(True)
        with patch.object(window,'preview') as preview:
            QTest.mousePress(window.timeline,Qt.MouseButton.LeftButton,pos=QPoint(200,45))
            QTest.mouseRelease(window.timeline,Qt.MouseButton.LeftButton,pos=QPoint(350,45))
            preview.assert_not_called()
            window.range_load.click()
            preview.assert_called_once()
        self.assertFalse(window.range_mode.isChecked())
        self.assertEqual((window.range_start.value(),window.range_end.value()),(2,5))
        self.assertEqual(window.timeline.selection_range,(2,5))
        window.range_mode.setChecked(False)
        # Ruler handles remain adjustable without moving clips.
        with patch.object(window,'preview'):
            QTest.mousePress(window.timeline,Qt.MouseButton.LeftButton,pos=QPoint(350,8))
            QTest.mouseRelease(window.timeline,Qt.MouseButton.LeftButton,pos=QPoint(400,8))
        self.assertEqual(window.range_end.value(),6)
        self.assertEqual(len(window.project.clips),1)
        target=str(self.root/'range.mp4')
        with patch('dyeditflow.ui.QFileDialog.getSaveFileName',return_value=(target,'')),patch.object(window,'launch_job') as launch:
            window.export_range()
            job=launch.call_args.args[0]
            self.assertEqual(job.project.clips[0].start,2)
            self.assertEqual(job.project.clips[0].end,6)
            self.assertEqual(job.target,target)
        window.lang.setCurrentIndex(0)
        self.assertNotEqual(window.range_mode.text(),'Select range')

    def test_selected_area_playback_maps_positions_stops_and_seeks_inside_selection(self):
        from PySide6.QtMultimedia import QMediaPlayer
        window=self.window()
        window.project=Project([Clip(str(self.source),0,10)])
        window.refresh()
        window.set_range(2,5)
        with patch.object(window,'launch_job') as launch:
            window.preview()
            job=launch.call_args.args[0]
            self.assertTrue(job.preview)
            self.assertEqual(job.project.duration,3)
            self.assertEqual(job.project.clips[0].start,2)
        self.assertEqual(window.render_bounds,(2,5))
        original=window.player
        player=Mock()
        player.source.return_value=QUrl.fromLocalFile(str(self.source))
        player.playbackState.return_value=QMediaPlayer.PlaybackState.PausedState
        window.player=player
        window.preview_mode='project'
        try:
            window.position_changed(1000)
            self.assertEqual(window.cursor,3)
            window.seek_timeline(4.5)
            player.setPosition.assert_called_with(2500)
            window.seek_timeline(7)
            player.setPosition.assert_called_with(3000)
            self.assertEqual(window.cursor,5)
            window.position_changed(3020)
            player.pause.assert_called()
            self.assertEqual(window.cursor,5)
            window.position_changed(0)
            self.assertEqual(window.cursor,5)
            window.play()
            player.setPosition.assert_called_with(0)
            self.assertFalse(window.range_ended)
            window.set_range(3,6)
            self.assertEqual(window.preview_mode,'none')
        finally:
            window.player=original

    def test_pending_range_edits_do_not_load_sources_or_start_rendering(self):
        window=self.window()
        window.project=Project([Clip(str(self.source),0,20)])
        window.refresh()
        with patch.object(window,'open_source') as source,patch.object(window,'launch_job') as launch:
            for start,end in ((2,5),(3,8),(4,9)):
                window.set_range(start,end)
                window.range_finished()
                window.seek_timeline(start+1)
            source.assert_not_called()
            launch.assert_not_called()
            self.assertIsNone(window.job)
            window.range_load.click()
            launch.assert_called_once()
            self.assertEqual(launch.call_args.args[0].project.duration,5)

    def test_audio_range_only_trims_selected_audio_and_can_move_and_export_independently(self):
        window=self.window()
        window.project=Project([Clip(str(self.source),0,10)],audio_clips=[AudioClip(str(self.source),1,7,at=2),AudioClip(str(self.source),0,3,at=0)])
        window.refresh()
        video=repr(window.project.clips)
        other=repr(window.project.audio_clips[1])
        window.timeline_select('audio',0)
        window.set_range(3,5)
        selection=window.selection_project()
        self.assertEqual(selection.clips,[])
        self.assertEqual(len(selection.audio_clips),1)
        self.assertEqual((selection.audio_clips[0].start,selection.audio_clips[0].end,selection.audio_clips[0].at),(2,4,0))
        self.assertEqual(window.timeline.range_scope,'audio')
        self.assertEqual(window.timeline.range_limits,(2,8))
        window.keep_piece()
        self.assertEqual((window.project.audio_clips[0].start,window.project.audio_clips[0].end,window.project.audio_clips[0].at),(2,4,3))
        self.assertEqual(repr(window.project.clips),video)
        self.assertEqual(repr(window.project.audio_clips[1]),other)
        window.undo()
        self.assertEqual(window.project.audio_clips[0].start,1)
        window.timeline_select('audio',0)
        window.move_audio(0,8)
        self.assertEqual(window.project.audio_clips[0].at,8)
        with patch('dyeditflow.ui.QFileDialog.getSaveFileName',return_value=(str(self.root/'voice.wav'),'')),patch.object(window,'launch_job') as launch:
            window.export_audio()
            self.assertEqual(launch.call_args.args[0].clip.path,str(self.source))
        window.timeline_select('video',0)
        window.set_range(1,3)
        self.assertEqual(window.selection_project().audio_clips,[])

    def test_toolbar_add_text_creates_timed_clip_without_starting_render(self):
        window=self.window()
        window.project=Project([Clip(str(self.source),0,10)])
        window.refresh()
        window.set_playhead(2)
        button=next(button for button,si,en in window.buttons if en=='Add text')
        with patch('dyeditflow.ui.QInputDialog.getMultiLineText',return_value=('My caption / සිංහල',True)),patch.object(window,'launch_job') as launch:
            button.click()
            launch.assert_not_called()
        self.assertEqual(window.project.text_clips[0].text,'My caption / සිංහල')
        self.assertEqual((window.project.text_clips[0].at,window.project.text_clips[0].end),(2,5))
        self.assertEqual(window.text_list.currentRow(),0)
        self.assertEqual(window.timeline.selection,('text',0))
        window.timeline_select('text',0)
        self.assertIn('Text',window.statusBar().currentMessage())

    def test_timeline_clip_toolbar_targets_audio_and_text_and_remains_outside_panels(self):
        from dyeditflow.model import TextClip
        window=self.window()
        window.project=Project([Clip(str(self.source),0,10)],audio_clips=[AudioClip(str(self.source),0,4,at=1)],text_clips=[TextClip('caption',0,3)])
        window.refresh()
        layout=window.centralWidget().layout()
        self.assertLess(layout.indexOf(window.clip_tools_scroll),layout.indexOf(window.timeline_scroll))
        self.assertLessEqual(window.minimumSizeHint().width(),1366)
        window.timeline_select('audio',0)
        self.assertIn('AUDIO',window.clip_selection_label.text())
        self.assertFalse(window.clip_buttons['Voice'].isEnabled())
        window.clip_buttons['Mute'].click()
        self.assertTrue(window.project.audio_clips[0].muted)
        self.assertEqual(window.clip_buttons['Mute'].text(),'Unmute')
        window.clip_buttons['→'].click()
        self.assertAlmostEqual(window.project.audio_clips[0].at,1+1/30)
        window.clip_buttons['Delete'].click()
        self.assertEqual(window.project.audio_clips,[])
        self.assertEqual(len(window.project.clips),1)
        window.clip_buttons['Undo'].click()
        self.assertEqual(len(window.project.audio_clips),1)
        window.timeline_select('text',0)
        self.assertFalse(window.clip_buttons['Mute'].isEnabled())
        self.assertFalse(window.split_button.isEnabled())
        window.clip_buttons['Delete'].click()
        self.assertEqual(window.project.text_clips,[])
        self.assertEqual(len(window.project.audio_clips),1)

    def test_design_panel_frame_colors_emoji_font_and_undo(self):
        window=self.window()
        window.project=Project([Clip(str(self.source),0,5)])
        window.refresh()
        with patch.object(window,'launch_job') as render:
            window.show_design()
            self.assertEqual(window.inspector_tabs.currentIndex(),1)
            panel=window.design
            panel.social_preset()
            self.assertEqual((window.project.width,window.project.height),(720,1280))
            self.assertTrue(window.project.frame.enabled)
            panel.set_color(panel.top_color,'#abcdef')
            panel.apply_frame()
            self.assertEqual(window.project.frame.top_color,'#abcdef')
            panel.target.setCurrentIndex(0)
            panel.content.setPlainText('DIY HOUSE 😀')
            panel.size.setValue(48)
            panel.bold.setChecked(True)
            panel.italic.setChecked(True)
            panel.apply_text()
            self.assertEqual(window.project.frame.top_text,'DIY HOUSE 😀')
            self.assertEqual(window.project.frame.top_style.size,48)
            self.assertTrue(window.project.frame.top_style.italic)
            render.assert_not_called()
            window.undo()
            self.assertEqual(window.project.frame.top_text,'')
            from dyeditflow.model import TextClip
            window.project.text_clips=[TextClip('Styled caption',0,3)]
            window.refresh()
            window.text_list.setCurrentRow(0)
            window.select_text(0)
            panel.target.setCurrentIndex(2)
            panel.size.setValue(60)
            panel.bold.setChecked(True)
            panel.position.setCurrentIndex(1)
            panel.apply_text()
            self.assertEqual(window.project.text_clips[0].style.position,'center')
            with patch('dyeditflow.ui.QInputDialog.getMultiLineText',return_value=('Edited caption',True)):
                window.edit_timed_text(False)
            self.assertEqual(window.project.text_clips[0].style.size,60)
            self.assertTrue(window.project.text_clips[0].style.bold)

    def test_scope_highlight_does_not_cover_other_track(self):
        timeline=Timeline()
        project=Project([Clip(str(self.source),0,5)],audio_clips=[AudioClip(str(self.source),0,5)])
        timeline.set_project(project,('audio',0))
        before=timeline.grab().toImage()
        timeline.range_scope='audio'
        timeline.range_index=0
        timeline.set_range(1,3)
        after=timeline.grab().toImage()
        self.assertEqual(before.pixelColor(210,45),after.pixelColor(210,45))
        self.assertNotEqual(before.pixelColor(210,90),after.pixelColor(210,90))
        timeline.close()

    def test_detach_voice_split_and_timed_text_editing_are_undoable(self):
        window=self.window()
        window.project=Project([Clip(str(self.source),1,5)])
        window.refresh()
        with patch('dyeditflow.ui.inspect_media',return_value={'audio':True}):
            window.detach_audio()
        self.assertTrue(window.project.clips[0].muted)
        self.assertEqual(window.active_kind,'audio')
        self.assertEqual((window.project.audio_clips[0].start,window.project.audio_clips[0].end),(1,5))
        window.set_playhead(2)
        window.split_clip()
        self.assertEqual(len(window.project.audio_clips),2)
        self.assertEqual(window.project.audio_clips[1].at,2)
        with patch('dyeditflow.ui.QInputDialog.getMultiLineText',return_value=('සිංහල text',True)):
            window.edit_timed_text(True)
        self.assertEqual(window.project.text_clips[0].at,2)
        self.assertEqual(window.clips.currentRow(),-1)
        self.assertEqual(window.audio_clips.currentRow(),-1)
        window.move_text(0,1)
        self.assertEqual(window.project.text_clips[0].at,1)
        window.undo()
        self.assertEqual(window.project.text_clips[0].at,2)
        saved=self.root/'text-voice.dyeproj'
        window.project.save(saved)
        self.assertEqual(Project.load(saved),window.project)
        selected=window.project.extract_range(1,3)
        self.assertEqual((selected.text_clips[0].at,selected.text_clips[0].end),(1,2))
