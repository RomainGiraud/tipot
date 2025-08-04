import sys
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

USAGE = "usage: assemble.py <folder>"

def common(input):
    input = set(input)
    filtered = set()
    for f in input:
        if all(g.startswith(f) for g in input):
            filtered.add(f)
    if len(filtered) > 1:
        raise ValueError(f"Multiple common prefixes found: {filtered}")
    return filtered.pop()

def assemble(files, output, nb_col):
    if len(files) % nb_col != 0:
        raise ValueError(f"Number of files ({len(files)}) is not a multiple of {nb_col}")
    rows = []
    ext = Path(output).suffix[1:]  # Get the file extension without the dot
    for n in range(0, len(files), nb_col):
        row = files[n:n + nb_col]
        input_files = ' '.join(row)
        output_file = f"temp_{n // nb_col + 1}.{ext}"
        rows.append(output_file)
        cmd = f'magick {input_files} +append {output_file}'
        subprocess.run(cmd, shell=True, check=True)

    cmd = f'magick {" ".join(rows)} -append {output}'
    subprocess.run(cmd, shell=True, check=True)

    # Clean up temporary files
    for f in rows:
        if Path(f).exists():
            Path(f).unlink()

def crop_image(image_path, width=1002, height=668):
    cmd = f'magick {image_path} -crop {width}x{height} {image_path}'
    subprocess.run(cmd, shell=True, check=True)

input_folder = Path(sys.argv[1])
name = input_folder.name
output_folder = Path(__file__).parent / '..' / 'maps'
final_filename = output_folder / f'{name}.png'

print(f"Processing area: {name}")

extract_id = re.compile(f'^{name}(\\d+)\\.\\w+$', re.IGNORECASE)
files = {}
for f in input_folder.glob(f'{name}*.png'):
    m = extract_id.match(str(f.name))
    if not m:
        # print(f"File {f} does not match expected pattern")
        continue
    files[f.name] = {
        'id': int(m.group(1)),
    }
# print(files)
sorted_files = sorted(files.items(), key=lambda x: x[1]['id'])
sorted_files = [str(input_folder / f[0]) for f in sorted_files]
assemble(sorted_files, final_filename, 4)
crop_image(final_filename)

csv_file = output_folder / '..' / 'data' / 'WorldMapArea.csv'
df_area = pd.read_csv(csv_file, sep=',', quotechar='"')
area_data = df_area[df_area["AreaName"].str.lower() == name.lower()]
if area_data.empty:
    print(f"No area found for name: {name}")
    exit(0)

area_id = area_data.ID.values[0]

csv_file = output_folder / '..' / 'data' / 'WorldMapOverlay.csv'
df_overlay = pd.read_csv(csv_file, sep=',', quotechar='"')
areas = df_overlay[df_overlay["MapArea"] == area_id]

for area in areas.iterrows():
    area = area[1]
    texture_name = area['TextureName']
    # print(f"Processing texture: {texture_name}")

    textures = []
    extract_id = re.compile(f'^{texture_name}(\\d+)\\.\\w+$', re.IGNORECASE)
    for f in input_folder.glob(f'{texture_name}*.png', case_sensitive=False):
        m = extract_id.match(str(f.name))
        if not m:
            continue
        textures.append(f.name)

    widthMax = area['TextureWidth']
    heightMax = area['TextureHeight']

    width = 0
    height = 0
    for texture in textures:
        cmd = f'magick composite -geometry +{width + area["OffsetX"]}+{height + area["OffsetY"]} {input_folder / texture} {final_filename} {final_filename}'
        subprocess.run(cmd, shell=True, check=True)
        width += 256
        if width >= widthMax:
            width = 0
            height += 256
