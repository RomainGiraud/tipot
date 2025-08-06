from pathlib import Path

import numpy as np
import pandas as pd

addon_folder = Path(__file__).parent / '..' / 'AddOns' / 'Tipot'
data_folder = Path(__file__).parent / '..' / 'data'
csv_file = data_folder / 'WorldMapArea.csv'
df_area = pd.read_csv(csv_file, sep=',', quotechar='"')

tmp = 'DB["areas"] = {'
for index, row in df_area.iterrows():
    area_name = row['AreaName']
    area_id = row['AreaID']
    print(f"Processing area: {area_name} (ID: {area_id})")
    tmp += f'["{area_name}"] = {area_id},'
tmp += "}"

with open(addon_folder / 'db_area.lua', 'w', newline='\n') as f:
    f.write(tmp)
    f.write('\n')
