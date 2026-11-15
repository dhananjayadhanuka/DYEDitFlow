"""Create portable, synthetic clean-Windows test inputs; never copies personal media."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dyeditflow.model import Project,Clip,AudioClip,TextClip
from dyeditflow.engine import FFMPEG,FLAGS


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',default='.cache/clean_windows_samples')
    options=parser.parse_args()
    folder=Path(options.output).resolve()
    archive=folder.with_name(folder.name+'.zip')
    paths=[folder/name for name in ('test-video.mp4','tone-880hz.wav','TND Edit sample.dyeproj','manifest.json')]
    if archive.exists() or any(path.exists() for path in paths):
        raise FileExistsError('Choose a new output folder; existing samples are preserved')
    folder.mkdir(parents=True,exist_ok=True)
    commands=[['-f','lavfi','-i','testsrc2=s=640x360:r=30:d=5','-f','lavfi','-i','sine=frequency=440:duration=5','-c:v','libx264','-preset','veryfast','-c:a','aac','-shortest',str(paths[0])],['-f','lavfi','-i','sine=frequency=880:duration=3','-c:a','pcm_s16le',str(paths[1])]]
    for command in commands:
        subprocess.run([FFMPEG,'-n','-v','error',*command],check=True,creationflags=FLAGS,timeout=60)
    project=Project([Clip(str(paths[0]),0,5,volume=.4)],width=720,height=1280,audio_clips=[AudioClip(str(paths[1]),0,3,.3,0,1)],text_clips=[TextClip('Timed text',1,3)])
    project.frame.enabled=True
    project.frame.top_text='TND Edit — CLEAN TEST'
    project.frame.bottom_text='සිංහල • English • 😊'
    project.save(paths[2])
    manifest={'kind':'synthetic test fixture; no personal media','files':{path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in paths[:3]}}
    paths[3].write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as output:
        for path in paths:
            output.write(path,path.name)
    print(json.dumps({'samples':str(folder),'archive':str(archive),'files':[p.name for p in paths]},ensure_ascii=False))


if __name__=='__main__': main()
