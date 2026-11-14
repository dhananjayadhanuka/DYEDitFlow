"""Export standalone trimmed video clips without modifying the source project."""
from copy import deepcopy
from pathlib import Path
from .engine import Renderer, Cancelled
from .model import Project


def plan_parts(project, folder, indices=None):
    project.validate()
    indices=list(range(len(project.clips))) if indices is None else list(indices)
    if not indices:
        raise ValueError('Import and split a video first')
    folder=Path(folder).resolve()
    if not folder.is_dir():
        raise ValueError('Select an existing output folder')
    plan=[]
    for index in indices:
        if index<0 or index>=len(project.clips):
            raise ValueError('Select a valid video clip')
        clip=deepcopy(project.clips[index])
        target=folder/f'{Path(clip.path).stem}_part_{index+1:03}.mp4'
        part=Project([clip],project.title,project.width,project.height,project.fps)
        part.frame=deepcopy(project.frame)
        part.title_style=deepcopy(project.title_style)
        plan.append((part,target))
    return plan


class PartsExporter:
    def __init__(self):
        self.renderer=Renderer()
        self.completed=[]

    def export(self, plan, progress=lambda value:None):
        targets=[Path(target).resolve() for _,target in plan]
        if len(targets)!=len(set(targets)) or not plan:
            raise ValueError('Output names must be unique')
        sources={Path(c.path).resolve() for p,_ in plan for c in p.clips+p.audio_clips}
        for part,target in plan:
            part.validate()
            if Path(target).exists() or Path(target).resolve() in sources:
                raise ValueError(f'Output already exists or is source media: {target}')
        total=sum(part.duration for part,_ in plan)
        elapsed=0
        for part,target in plan:
            if self.renderer.cancelled.is_set():
                raise Cancelled('Export cancelled')
            self.renderer.render(part,target,lambda value,offset=elapsed,duration=part.duration:progress((offset+duration*value)/total))
            self.completed.append(str(target))
            elapsed+=part.duration
        progress(1)
