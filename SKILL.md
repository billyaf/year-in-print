---
name: year-in-print
description: Turn one year of daily numbers (CSV) into a designed 12-page A4 book in Adobe InDesign, still fully editable. Use for a yearly report or personal log with one value per day, such as rainfall, distance, sales or visitors. Needs macOS and InDesign.
---

# year-in-print

Set up once: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

1. **Start from an example.** Copy `examples/running` (English) or `examples/rain` (Indonesian) to a new folder. Never edit the examples.
2. **Data.** Write `data.csv` as `date,value` with every day of one calendar year. If days are missing, ask the person what they mean. Never fill gaps with 0 or a guess.
3. **Facts first.** Run `.venv/bin/python build.py <folder> --facts` and read the numbers.
4. **Text.** Write `content.json` from those facts.
   - Use `{words}` for every number that comes from the data.
   - Titles state what was found. "Six months carried 68 percent" is better than "Monthly statistics".
   - Check typed claims, such as month names, against the data.
   - Add no causes, quotes or people the person did not give you.
   - Set `thresholds` where the unit has a natural break. Ask if unsure.
5. **Theme.** Choose `primary` and `accent` from the subject. White text sits on both. `_dark` and `_light` are the shadows and highlights of the pictures.
6. **Build.** Run `.venv/bin/python build.py <folder>`. Fix every `FAIL`: shorten the text, do not shrink the type.
7. **Look.** Open every image in `out/preview/`. Check line breaks in the big titles, the gap label on the cover, and text over pictures. Fix and build again.
8. **Hand over** `report.indd` and `report.pdf`. Say that the colours are RGB and that data or pictures are fictional or generated when they are.

If the build says `report.indd` is open, ask the person to save and close it. Do not close it for them.
