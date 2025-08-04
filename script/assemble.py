import sys
import re
import subprocess

USAGE = "usage: assemble.py <column number> <input_file> <output_file>"

nb_col = int(sys.argv[1])
input = sorted(sys.argv[2:])

def common(input):
    input = set(input)
    filtered = set()
    for f in input:
        if all(g.startswith(f) for g in input):
            filtered.add(f)
    if len(filtered) > 1:
        raise ValueError(f"Multiple common prefixes found: {filtered}")
    return filtered.pop()

extract_name = re.compile(r'^(\w+)(\d+?)\.(\w+)$')
files = {}

for f in input:
    m = extract_name.match(f)
    files[f] = {
        'zone': m.group(1),
        'id': int(m.group(2)),
        'ext': m.group(3),
    }

name = common(d['zone'] for d in files.values())
ext = common(d['ext'] for d in files.values())
print(f'name: {name}')
print(f'extension: {ext}')

extract_id = re.compile(f'^{name}(\\d+)\\.\\w+$')
for f,d in files.items():
    m = extract_id.match(f)
    d['id'] = int(m.group(1))
sorted_files = sorted(files.items(), key=lambda x: x[1]['id'])
# print(sorted_files)

if len(sorted_files) % nb_col != 0:
    raise ValueError(f"Number of files ({len(sorted_files)}) is not a multiple of {nb_col}")

rows = []
for n in range(0, len(sorted_files), nb_col):
    row = sorted_files[n:n + nb_col]
    input_files = ' '.join(f"{name}{d['id']}.{d['ext']}" for _, d in row)
    output_file = f"temp_out_{name}{n // nb_col + 1}.{ext}"
    rows.append(output_file)
    cmd = f'magick {input_files} +append {output_file}'
    subprocess.run(cmd, shell=True, check=True)

cmd = f'magick {" ".join(rows)} -append {name}.{ext}'
subprocess.run(cmd, shell=True, check=True)

cmd = f'rm {" ".join(rows)}'
subprocess.run(cmd, shell=True, check=True)
