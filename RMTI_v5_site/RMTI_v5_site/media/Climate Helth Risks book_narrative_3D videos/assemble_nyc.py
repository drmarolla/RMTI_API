import glob, os, subprocess, imageio_ffmpeg

FOLDER = os.path.dirname(os.path.abspath(__file__))
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
OUT_MP4 = os.path.join(FOLDER, 'rmti_megacity_new_york.mp4')

def find_shot(idx, ext):
    kind = 'Video' if ext == 'mp4' else 'narrative'
    return glob.glob(os.path.join(FOLDER, f'{idx}.*{kind}*.{ext}'))[0]

part_files = []
for idx in range(1, 6):
    vid = find_shot(idx, 'mp4')
    aud = find_shot(idx, 'mp3')
    part = os.path.join(FOLDER, f'_tmp_part_{idx}.mp4')
    subprocess.run([
        FFMPEG, '-y', '-i', vid, '-i', aud,
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-r', '24',
        '-c:a', 'aac', '-b:a', '192k', '-shortest', part
    ], check=True)
    part_files.append(part)

list_txt = os.path.join(FOLDER, '_concat.txt')
with open(list_txt, 'w', encoding='utf-8') as f:
    for p in part_files:
        f.write(f"file '{p}'\n")

subprocess.run([
    FFMPEG, '-y', '-f', 'concat', '-safe', '0', '-i', list_txt,
    '-c', 'copy', OUT_MP4
], check=True)

for p in part_files + [list_txt]:
    os.remove(p)

print('DONE! File ready to upload:', OUT_MP4)
