"""Repeatable local validation + dependency inventory. Does not build/install anything."""
from pathlib import Path
from datetime import datetime,timezone
import argparse
import hashlib
import importlib.metadata as metadata
import json
import platform
import re
import subprocess
import sys


def run(args,root,timeout=600):
    result=subprocess.run(args,cwd=root,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
    return {'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--inventory-only',action='store_true')
    parser.add_argument('--report',default='.cache/release_check.json')
    options=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    report={'product':'TND Edit','time_utc':datetime.now(timezone.utc).isoformat(),'platform':platform.platform(),'python':platform.python_version(),'packages':[]}
    for name in ('PySide6','PySide6_Essentials','PySide6_Addons','shiboken6','imageio-ffmpeg'):
        item=metadata.metadata(name)
        report['packages'].append({'name':name,'version':metadata.version(name),'declared_license':item.get('License-Expression') or item.get('License')})
    import imageio_ffmpeg
    binary=Path(imageio_ffmpeg.get_ffmpeg_exe())
    report['ffmpeg']={'sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'version':imageio_ffmpeg.get_ffmpeg_version(),'license':run([str(binary),'-L'],root,30),'build':run([str(binary),'-buildconf'],root,30)}
    report['dependency_check']=run([sys.executable,'-m','pip','check'],root,60)
    report['clean_windows_10_11']='NOT TESTED'
    report['redistribution_compliance']='NOT COMPLETE: corresponding sources/notices and exact bundle audit required'
    if not options.inventory_only:
        report['tests']=run([sys.executable,'-m','unittest','discover','-s','tests','-v'],root)
        output=report['tests']['stdout']+'\n'+report['tests']['stderr']
        count=re.search(r'Ran (\d+) tests? in ([\d.]+)s',output)
        report['test_count']=int(count.group(1)) if count else None
        report['test_seconds']=float(count.group(2)) if count else None
        report['test_ok']=report['tests']['exit_code']==0 and count is not None
        report['metrics']=[json.loads(line.split('READINESS_METRIC ',1)[1]) for line in output.splitlines() if line.startswith('READINESS_METRIC ')]
    target=Path(options.report)
    if not target.is_absolute(): target=root/target
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'report':str(target),'test_count':report.get('test_count'),'test_ok':report.get('test_ok'),'test_seconds':report.get('test_seconds'),'metrics':report.get('metrics',[]),'dependency_check_ok':report['dependency_check']['exit_code']==0},ensure_ascii=False))
    return 0 if report['dependency_check']['exit_code']==0 and (options.inventory_only or report.get('test_ok')) else 1


if __name__=='__main__': sys.exit(main())
