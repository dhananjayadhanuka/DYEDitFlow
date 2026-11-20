"""Shared rendered preview/export engine. No shell invocation."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
from .styling import paint_text

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FLAGS = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}

def is_image(path):
    return Path(path).suffix.lower() in IMAGE_EXTENSIONS

def inspect_media(path):
    path = str(Path(path).resolve())
    if not Path(path).is_file():
        raise ValueError('Media file not found')
    if is_image(path):
        from PySide6.QtGui import QImageReader
        reader = QImageReader(path)
        reader.setAutoTransform(True)
        image = reader.read()
        if image.isNull() or reader.supportsAnimation():
            raise ValueError('Choose a readable still PNG, JPEG, BMP or WebP image')
        return {'duration': 86400.0, 'size': (image.width(), image.height()), 'video': True, 'audio': False, 'image': True}
    probe = shutil.which('ffprobe')
    if probe:
        import json
        result = subprocess.run([probe, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path], capture_output=True, timeout=30, creationflags=FLAGS)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors='replace')[-2000:])
        data = json.loads(result.stdout)
        video = next((s for s in data['streams'] if s['codec_type'] == 'video' and not s.get('disposition', {}).get('attached_pic')), None)
        audio = any(s['codec_type'] == 'audio' for s in data['streams'])
        if video is None and not audio:
            raise ValueError('No supported video or audio stream')
        return {'duration': float(data['format']['duration']), 'size': (video['width'], video['height']) if video else None, 'video': video is not None, 'audio': audio}
    # Development fallback until FFprobe is bundled.
    result = subprocess.run([FFMPEG, '-hide_banner', '-i', path], capture_output=True, timeout=30, creationflags=FLAGS)
    info = result.stderr.decode(errors='replace')
    duration = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', info)
    size = re.search(r'Video:.*? (\d{2,5})x(\d{2,5})', info)
    # Audio files can contain album-cover images; do not treat those as timeline video.
    if '(attached pic)' in info and 'Video:' in info and info.count('Video:') == 1:
        size = None
    audio = 'Audio:' in info
    if not duration or (not size and not audio):
        raise ValueError('Cannot read media duration or streams')
    h, m, s = map(float, duration.groups())
    return {'duration': h * 3600 + m * 60 + s, 'size': tuple(map(int, size.groups())) if size else None, 'video': bool(size), 'audio': audio}


class Cancelled(Exception):
    pass


class Renderer:
    def __init__(self, cache=None):
        self.cancelled = threading.Event()
        self.cache = cache

    def cancel(self):
        self.cancelled.set()

    def execute(self, args, duration, progress):
        with tempfile.TemporaryFile() as log:
            process = subprocess.Popen([FFMPEG, '-hide_banner', '-nostdin', '-y', *args[:], '-progress', 'pipe:1', '-nostats'], stdout=subprocess.PIPE, stderr=log, creationflags=FLAGS)
            def watchdog():
                while process.poll() is None:
                    if self.cancelled.wait(.1):
                        if process.poll() is None:
                            process.terminate()
                        return
            watcher = threading.Thread(target=watchdog, daemon=True)
            watcher.start()
            try:
                for line in process.stdout:
                    if line.startswith(b'out_time_us='):
                        try:
                            progress(min(.999, int(line.split(b'=')[1]) / 1_000_000 / duration))
                        except ValueError:
                            pass
                code = process.wait()
                watcher.join(timeout=1)
                if self.cancelled.is_set():
                    raise Cancelled('Render cancelled')
                if code:
                    log.seek(0)
                    raise RuntimeError(log.read().decode(errors='replace')[-4000:])
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                process.stdout.close()

    def render_audio(self, clip, destination, progress=lambda value:None):
        clip.validate()
        target=Path(destination).resolve()
        if target.suffix.lower()!='.wav':
            raise ValueError('Choose a WAV output filename')
        if target.exists() or target==Path(clip.path).resolve():
            raise ValueError('Choose a new output filename; source and existing files are preserved')
        meta=inspect_media(clip.path)
        if not meta['audio'] or clip.end>meta['duration']+.05:
            raise ValueError('No audio or trim exceeds source duration')
        af=f'aresample=48000,aformat=channel_layouts=stereo,volume={0 if clip.muted else clip.volume}'
        if clip.fade:
            af+=f',afade=t=in:d={clip.fade},afade=t=out:st={clip.duration-clip.fade}:d={clip.fade}'
        with tempfile.TemporaryDirectory(prefix='dyedit-audio-',dir=target.parent) as folder:
            staged=Path(folder)/'audio.wav'
            self.execute(['-ss',str(clip.start),'-i',clip.path,'-vn','-af',af,'-t',str(clip.duration),'-c:a','pcm_s16le',str(staged)],clip.duration,progress)
            if target.exists():
                raise ValueError('Output already exists')
            staged.rename(target)
            progress(1)

    def render(self, project, destination, progress=lambda value: None, preview=False, preview_height=480):
        project.validate()
        if not project.clips and not project.audio_clips and not project.text_clips:
            raise ValueError('Add at least one clip')
        target = Path(destination).resolve()
        if target.exists():
            raise ValueError('Choose a new output filename; existing files are preserved')
        if any(Path(c.path).resolve() == target for c in project.clips + project.audio_clips):
            raise ValueError('Output cannot replace source media')
        if shutil.disk_usage(target.parent).free < 100 * 1024 * 1024:
            raise ValueError('At least 100 MB free space required')
        width, height = project.width, project.height
        if preview:
            if preview_height not in (360,480,720):
                raise ValueError('Preview quality must be 360p, 480p or 720p')
            height = preview_height
            width = round(project.width / project.height * height / 2) * 2
        bar_top,bar_bottom,content_height=project.frame.geometry(height)
        with tempfile.TemporaryDirectory(prefix='dyedit-', dir=target.parent) as temp:
            work = Path(temp)
            for i, clip in enumerate(project.clips):
                if self.cancelled.is_set():
                    raise Cancelled()
                key = self.cache.key(clip,width,height,project.fps,FFMPEG+str((bar_top,bar_bottom))+"pcm-mov-v1") if preview and self.cache else None
                if key and self.cache.restore(key,work/f'{i}.mov'):
                    progress((i+1)/(len(project.clips)+1))
                    continue
                metadata = inspect_media(clip.path)
                if not metadata['video']:
                    raise ValueError('Video track contains an audio-only file; import it as audio')
                if clip.end > metadata['duration'] + .05:
                    raise ValueError('Trim end exceeds source duration')
                if metadata.get('image'):
                    args = ['-loop', '1', '-framerate', str(project.fps), '-i', clip.path]
                else:
                    args = ['-ss', str(clip.start), '-i', clip.path]
                if not metadata['audio']:
                    args += ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
                vf = f'scale={width}:{content_height}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={width}:{height}:(ow-iw)/2:{bar_top}+({content_height}-ih)/2,setsar=1,fps={project.fps},format=yuv420p'
                af = f'aresample=48000,aformat=channel_layouts=stereo,volume={0 if clip.muted else clip.volume},apad'
                if clip.fade:
                    vf += f',fade=t=in:d={clip.fade},fade=t=out:st={clip.duration-clip.fade}:d={clip.fade}'
                    af += f',afade=t=in:d={clip.fade},afade=t=out:st={clip.duration-clip.fade}:d={clip.fade}'
                # PCM audio and a precise MOV timebase avoid AAC encoder padding
                # lengthening each tiny animation frame before concatenation.
                args += ['-map', '0:v:0', '-map', '0:a:0' if metadata['audio'] else '1:a:0', '-vf', vf, '-af', af, '-t', str(clip.duration), '-c:v', 'libx264', '-preset', 'ultrafast' if preview else 'veryfast', '-crf', '25' if preview else '20', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', '-video_track_timescale', '90000', str(work / f'{i}.mov')]
                self.execute(args, clip.duration, lambda p, n=i: progress((n+p)/(len(project.clips)+1)))
                if key:
                    try:
                        self.cache.store(key,work/f'{i}.mov')
                    except OSError:
                        pass  # Cache is optional; an otherwise valid render remains usable.
            (work / 'list.txt').write_text(''.join(f"file '{i}.mov'\n" for i in range(len(project.clips))), encoding='utf-8')
            if project.clips:
                args = ['-f', 'concat', '-safe', '0', '-i', str(work / 'list.txt')]
            else:
                args = ['-f', 'lavfi', '-i', f'color=black:s={width}x{height}:r={project.fps}:d={project.duration}', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
            next_input = 1 if project.clips else 2
            audio_labels = []
            filters = []
            if project.audio_clips:
                base_audio = '0:a:0' if project.clips else '1:a:0'
                filters.append(f'[{base_audio}]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={project.duration},asetpts=PTS-STARTPTS[baseaudio]')
                audio_labels.append('[baseaudio]')
                for n, clip in enumerate(project.audio_clips):
                    meta = inspect_media(clip.path)
                    if not meta['audio'] or clip.end > meta['duration'] + .05:
                        raise ValueError('Audio is missing or trim end exceeds its duration')
                    args += ['-ss', str(clip.start), '-t', str(clip.duration), '-i', clip.path]
                    af = f'[{next_input}:a:0]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={clip.duration},asetpts=PTS-STARTPTS,volume={0 if clip.muted else clip.volume}'
                    if clip.fade:
                        af += f',afade=t=in:d={clip.fade},afade=t=out:st={clip.duration-clip.fade}:d={clip.fade}'
                    af += f',adelay={round(clip.at*48000)}S:all=1[music{n}]'
                    filters.append(af)
                    audio_labels.append(f'[music{n}]')
                    next_input += 1
                filters.append(''.join(audio_labels) + f'amix=inputs={len(audio_labels)}:duration=first:normalize=0,alimiter=limit=0.95:level=false:latency=1[amixed]')
            # A longer music track extends the project with black video.
            extend = max(0, project.duration-project.video_duration) if project.clips else 0
            video_label = '0:v:0'
            if extend > 1e-8:
                filters.append(f'[0:v:0]tpad=stop_mode=add:stop_duration={extend}[extended]')
                video_label = 'extended'
            if project.frame.enabled:
                boxes=[]
                if bar_top:
                    boxes.append(f'drawbox=x=0:y=0:w=iw:h={bar_top}:color=0x{project.frame.top_color[1:]}:t=fill')
                if bar_bottom:
                    boxes.append(f'drawbox=x=0:y={height-bar_bottom}:w=iw:h={bar_bottom}:color=0x{project.frame.bottom_color[1:]}:t=fill')
                if boxes:
                    filters.append(f'[{video_label}]'+','.join(boxes)+'[framed]')
                    video_label='framed'
            titles=([(project.title,0,project.duration,project.title_style,None)] if project.title else [])+[(t.text,t.at,t.end,t.style,None) for t in project.text_clips]
            if project.frame.enabled:
                if bar_top and project.frame.top_text:
                    titles.append((project.frame.top_text,0,project.duration,project.frame.top_style,'top'))
                if bar_bottom and project.frame.bottom_text:
                    titles.append((project.frame.bottom_text,0,project.duration,project.frame.bottom_style,'bottom'))
            for title_index,(title_text,title_start,title_end,style,region) in enumerate(titles):
                overlay=paint_text(project,width,height,title_text,style,region)
                title_path=work/f'title-{title_index}.png'
                overlay.save(str(title_path))
                args += ['-i', str(title_path)]
                label=f'vtitle{title_index}'
                filters.append(f"[{video_label}][{next_input}:v:0]overlay=0:0:enable='gte(t,{title_start})*lt(t,{title_end})'[{label}]")
                video_label = label
                next_input+=1
            if filters:
                args += ['-filter_complex', ';'.join(filters)]
            args += ['-map', f'[{video_label}]' if video_label!='0:v:0' else video_label]
            args += ['-map', '[amixed]' if project.audio_clips else ('0:a:0' if project.clips else '1:a:0')]
            args += ['-c:v', 'libx264', '-preset', 'ultrafast' if preview else 'veryfast', '-crf', '25' if preview else '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-ar', '48000', '-ac', '2', '-t', str(project.duration)]
            staged = work / 'output.mp4'
            args += ['-movflags', '+faststart', str(staged)]
            self.execute(args, project.duration, lambda p: progress((len(project.clips)+p)/(len(project.clips)+1)))
            if self.cancelled.is_set():
                raise Cancelled()
            # Windows rename fails if destination appeared during rendering.
            if target.exists():
                raise ValueError('Output filename already exists')
            staged.rename(target)
            progress(1)
