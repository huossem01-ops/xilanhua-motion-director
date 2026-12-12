"""Locate and remux the verified Tsinghua v4 mix. No downloads or beat analysis."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

DIGEST = '70f85873636abffc6bec43f223ceda1b59a04e7caa1c0eaeab681f386e97528d'
DURATION = 1165 / 30
SAMPLES = 1711036  # Per channel in the verified 44.1 kHz AAC decode.
ROOT = Path(__file__).resolve().parents[1]


def audio_hash(file):
    result = subprocess.check_output([
        'ffmpeg','-nostdin','-v','error','-xerror','-i',str(Path(file).resolve()),
        '-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-'],text=True)
    return result.strip().split('=')[-1]


def original(file):
    if audio_hash(file) != DIGEST:
        return False
    raw = subprocess.check_output([
        'ffprobe','-v','error','-select_streams','a:0','-show_entries',
        'stream=start_time,duration,sample_rate,channels','-of','json',str(Path(file).resolve())])
    stream = json.loads(raw)['streams'][0]
    return (abs(float(stream['start_time'])) < .001 and
            abs(float(stream['duration']) - 38.799) < .01 and
            stream['sample_rate'] == '44100' and stream['channels'] == 2)


def locate():
    override = os.getenv('THU_V4_MIX')
    if override:
        paths = [Path(override).expanduser()]
    else:
        roots = [Path.cwd()/'reference', ROOT.parent.parent/'reference', ROOT/'assets']
        paths = [d/name for d in roots for name in ('thu-v4.m4a','thu-v4.mp4')]
    for path in paths:
        if path.is_file():
            if original(path):
                return path.resolve()
            raise ValueError(f'{path} 与清华 v4 原混音不符，请核实文件或设置 THU_V4_MIX。')
    raise ValueError('未找到清华 v4 原混音。放入 reference/thu-v4.m4a 或设置 THU_V4_MIX 指向原片或无损抽取的 M4A。未另配音乐。')


def mux(video,out):
    video,out = video.resolve(),out.resolve()
    if out.exists():
        raise ValueError('choose a new output path')
    source = locate()
    info = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=start_time,duration','-of','json',video]))['streams'][0]
    duration = float(info['duration'])
    if abs(float(info['start_time'])) > .001 or duration <= 0:
        raise ValueError('need a positive duration and first video timestamp zero')
    full = abs(duration - DURATION) < .001
    args = ['ffmpeg','-nostdin','-n','-v','error','-i',video]
    if duration > DURATION and not full:
        # Repeat the audio stream, never a whole input video.
        # Decoded PCM avoids concatenating encoder padding on each loop.
        print('长版沿用原混音循环，复听每个接缝。',file=sys.stderr)
    args += ['-i',source,'-map','0:v:0','-map','1:a:0','-c:v','copy']
    if full:
        args += ['-c:a','copy']
    else:
        fade = min(.18,duration/3)
        loop = f'aloop=loop=-1:size={SAMPLES},' if duration>DURATION else ''
        args += ['-af',f'{loop}atrim=duration={duration},afade=t=out:st={duration-fade}:d={fade}',
                 '-c:a','aac','-b:a','256k']
    subprocess.run(args+['-movflags','+faststart',out],check=True)
    if full and not original(out):
        raise ValueError('output audio differs from the v4 mix')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='command',required=True)
    sub.add_parser('locate')
    m = sub.add_parser('mux')
    m.add_argument('video',type=Path)
    m.add_argument('output',type=Path)
    sub.add_parser('verify').add_argument('file',type=Path)
    a = cli.parse_args()
    try:
        if a.command == 'locate':
            print(locate())
        elif a.command == 'mux':
            mux(a.video,a.output)
        elif not original(a.file):
            sys.exit('未匹配清华 v4 原混音')
        else:
            print('已匹配清华 v4 原混音及零时刻起点')
    except (OSError,ValueError,KeyError,IndexError,subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
