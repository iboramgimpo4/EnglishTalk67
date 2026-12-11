from PIL import Image
import os, glob
total_before = total_after = 0
for p in sorted(glob.glob('assets/img/countries/*.jpg')):
    before = os.path.getsize(p)
    total_before += before
    im = Image.open(p)
    if im.mode != 'RGB':
        im = im.convert('RGB')
    if im.size != (1536, 1024):
        im = im.resize((1536, 1024), Image.LANCZOS)
    tmp = p + '.tmp'
    im.save(tmp, 'JPEG', quality=90, progressive=True, optimize=True)
    after = os.path.getsize(tmp)
    os.replace(tmp, p)
    total_after += after
    print(f'{os.path.basename(p)}  {before/1024:.0f}KB -> {after/1024:.0f}KB')
print(f'TOTAL {total_before/1024/1024:.2f}MB -> {total_after/1024/1024:.2f}MB')
