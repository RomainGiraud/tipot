Get-ChildItem -Attributes Directory C:\Users\Romain\Downloads\mpqeditor_en_v3.6.0.868\x64\Work\Interface\WorldMap | ForEach-Object { uv run .\script\assemble.py $_.FullName }
