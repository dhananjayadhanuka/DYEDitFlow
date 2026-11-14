from dataclasses import dataclass, asdict, field, replace
from copy import deepcopy
from pathlib import Path
import json
import math
import os
import tempfile
from .styling import TextStyle,FrameStyle,load_style,load_frame


@dataclass
class Clip:
    path: str
    start: float = 0
    end: float = 1
    volume: float = 1
    fade: float = 0
    muted: bool = field(default=False, kw_only=True)

    @property
    def duration(self):
        return self.end - self.start

    def validate(self):
        if not isinstance(self.muted,bool):
            raise ValueError('Mute must be true or false')
        values = (self.start, self.end, self.volume, self.fade)
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
            raise ValueError('Clip values must be finite numbers')
        if self.start < 0 or self.duration <= 0 or not 0 <= self.volume <= 2 or not 0 <= self.fade <= self.duration / 2:
            raise ValueError('Invalid trim, volume or fade')
        if not Path(self.path).is_file():
            raise ValueError(f'Missing media: {self.path}')


@dataclass
class AudioClip(Clip):
    at: float = 0

    def validate(self):
        super().validate()
        if not isinstance(self.at, (int, float)) or not math.isfinite(self.at) or not 0 <= self.at <= 86400:
            raise ValueError('Audio timeline start must be between 0 and 86400 seconds')


@dataclass
class TextClip:
    text: str
    at: float
    end: float
    style: TextStyle = field(default_factory=TextStyle)

    @property
    def duration(self):
        return self.end-self.at

    def validate(self):
        if not isinstance(self.text,str) or not self.text.strip() or len(self.text)>2000:
            raise ValueError('Text must contain 1 to 2000 characters')
        if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (self.at,self.end)) or not 0<=self.at<self.end<=86400:
            raise ValueError('Text start/end must form a positive interval within 24 hours')
        self.style.validate()


@dataclass
class Project:
    clips: list[Clip]
    title: str = ''
    width: int = 1280
    height: int = 720
    fps: int = 30
    audio_clips: list[AudioClip] = field(default_factory=list)
    text_clips: list[TextClip] = field(default_factory=list)
    frame: FrameStyle = field(default_factory=FrameStyle)
    title_style: TextStyle = field(default_factory=TextStyle)

    @property
    def video_duration(self):
        return sum(c.duration for c in self.clips)

    @property
    def duration(self):
        return max(self.video_duration, max((c.at + c.duration for c in self.audio_clips+self.text_clips), default=0))

    def validate(self):
        self.frame.validate()
        self.title_style.validate()
        if not isinstance(self.title, str) or len(self.title) > 2000:
            raise ValueError('Invalid title')
        if self.width not in (720, 1280, 1920) or self.height not in (720, 1080, 1280, 1920) or self.fps not in (24, 30, 60):
            raise ValueError('Unsupported project resolution / FPS')
        if len(self.clips) > 1000 or len(self.audio_clips) > 1000:
            raise ValueError('Project supports at most 1000 video and 1000 audio clips')
        for clip in self.clips + self.audio_clips:
            clip.validate()
        if len(self.text_clips)>1000:
            raise ValueError('At most 1000 text clips are supported')
        for text in self.text_clips:
            text.validate()

    def detach_audio(self,index):
        video=self.clips[index]
        at=sum(c.duration for c in self.clips[:index])
        if any(a.path==video.path and a.start==video.start and a.end==video.end and a.at==at for a in self.audio_clips):
            raise ValueError('This source audio already exists at this position')
        audio=AudioClip(video.path,video.start,video.end,video.volume,video.fade,at,muted=video.muted)
        audio.validate()
        self.audio_clips.append(audio)
        video.muted=True
        return len(self.audio_clips)-1

    def selected_piece(self,kind,index,start,end):
        entries=self.audio_clips if kind=='audio' else self.clips
        original=entries[index]
        at=original.at if kind=='audio' else sum(c.duration for c in self.clips[:index])
        if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (start,end)):
            raise ValueError('Invalid selection')
        if start<at-0.001 or end>at+original.duration+0.001 or end-start<1/self.fps-0.001:
            raise ValueError('Select an area inside this clip')
        start=max(start,at)
        end=min(end,at+original.duration)
        if original.fade and (start>at+0.001 or end<at+original.duration-0.001):
            raise ValueError('Remove this clip fade before trimming the area')
        piece=replace(original,start=original.start+start-at,end=original.start+end-at)
        if kind=='audio':
            piece.at=start
        piece.validate()
        return piece

    def split(self, kind, index, position):
        entries = self.audio_clips if kind == 'audio' else self.clips
        clip = entries[index]
        at = clip.at if kind == 'audio' else sum(c.duration for c in entries[:index])
        # All edit cursor positions snap to the project frame grid.
        offset = round((position-at)*self.fps)/self.fps
        if offset < 1/self.fps-1e-8 or clip.duration-offset < 1/self.fps-1e-8:
            raise ValueError('Place the playhead inside the selected clip, at least one frame from each edge')
        if clip.fade:
            raise ValueError('Remove the fade before splitting; apply fades to the resulting clips afterwards')
        left = replace(clip, end=clip.start+offset)
        right = replace(clip, start=clip.start+offset)
        if kind == 'audio':
            right.at = clip.at+offset
        left.validate()
        right.validate()
        entries[index:index+1] = [left,right]

    def save(self, filename):
        self.validate()
        target = Path(filename).resolve()
        if any(Path(clip.path).resolve() == target for clip in self.clips + self.audio_clips):
            raise ValueError('Project save cannot overwrite source media')
        data = asdict(self)
        data['version'] = 5
        for clip in data['clips'] + data['audio_clips']:
            try:
                clip['path'] = os.path.relpath(Path(clip['path']).resolve(), target.parent)
            except ValueError:
                pass
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temp = tempfile.mkstemp(dir=target.parent, suffix='.tmp')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, target)
        finally:
            Path(temp).unlink(missing_ok=True)

    def extract_range(self, start, end):
        """Build a non-destructive, rebased project for a video time interval."""
        self.validate()
        if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (start,end)):
            raise ValueError('Choose a valid start and end')
        start=round(start*self.fps)/self.fps
        end=round(end*self.fps)/self.fps
        if start<0 or end>self.video_duration+1e-8 or end-start<1/self.fps-1e-8:
            raise ValueError('Select at least one frame within the video timeline')
        videos,audios=[],[]
        cursor=0
        def slice_clip(clip,at):
            left,right=max(start,at),min(end,at+clip.duration)
            if right-left<1e-8:
                return None
            partial=left>at+1e-8 or right<at+clip.duration-1e-8
            if partial and clip.fade:
                raise ValueError('Remove fades on clips cut by the range edges, then export the range')
            sliced=replace(clip,start=clip.start+left-at,end=clip.start+right-at)
            if isinstance(sliced,AudioClip):
                sliced.at=left-start
            return sliced
        for clip in self.clips:
            sliced=slice_clip(clip,cursor)
            if sliced:
                videos.append(sliced)
            cursor+=clip.duration
        for clip in self.audio_clips:
            sliced=slice_clip(clip,clip.at)
            if sliced:
                audios.append(sliced)
        result=Project(videos,self.title,self.width,self.height,self.fps,audios)
        result.text_clips=[replace(deepcopy(t),at=max(start,t.at)-start,end=min(end,t.end)-start) for t in self.text_clips if max(start,t.at)<min(end,t.end)]
        result.frame=deepcopy(self.frame)
        result.title_style=deepcopy(self.title_style)
        result.validate()
        return result

    @classmethod
    def load(cls, filename):
        source = Path(filename).resolve()
        if source.stat().st_size > 10_000_000:
            raise ValueError('Project file too large')
        data = json.loads(source.read_text(encoding='utf-8'))
        version = data.pop('version', None)
        if version not in (1, 2, 3, 4, 5):
            raise ValueError('Unsupported project version')
        clips = data.pop('clips')
        audio = data.pop('audio_clips', []) if version in (2,3,4,5) else []
        texts=data.pop('text_clips',[])
        if not isinstance(texts,list) or len(texts)>1000:
            raise ValueError('Invalid text clip list')
        if not isinstance(clips, list) or len(clips) > 1000 or not isinstance(audio, list) or len(audio) > 1000:
            raise ValueError('Invalid clip list')
        for item in clips + audio:
            item['path'] = str((source.parent / item['path']).resolve())
        for item in texts:
            if 'style' in item:
                item['style']=load_style(item['style'])
        if 'frame' in data:
            data['frame']=load_frame(data['frame'])
        if 'title_style' in data:
            data['title_style']=load_style(data['title_style'])
        project = cls(clips=[Clip(**item) for item in clips], audio_clips=[AudioClip(**item) for item in audio], text_clips=[TextClip(**item) for item in texts], **data)
        project.validate()
        return project
