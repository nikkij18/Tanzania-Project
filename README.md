# Give every dose its time

GLOH 2281 Global Health Promotion, final team presentation: malaria treatment adherence in Muheza District, Tanga Region, Tanzania.

One self-contained page (`presentation.html`) with fonts, map data and the radio spot built in, so it works offline.

## Presenting

Open `presentation.html` in a browser. A key with the keyboard shortcuts shows on the first screen (press **K** to bring it back).

- **Presentation mode**: click, → or space to advance; ← to go back; 1–6 jump to a section.
- **Video mode**: press **V** (or pick it on the key) and it plays by itself; space pauses.
- **F** full screen · **N** speaker notes · **P** presenter window · **T** 20-minute timer · **R** pitch teleprompter · **S** paper sounds.

## Editing

The source is `build/src.html`. After editing it, rebuild:

```
python3 build/build.py
```

Map geometry (`build/geo.js`) comes from Natural Earth and geoBoundaries (Tanzania NBS / UN OCHA ROSA). To regenerate it, download the source files listed at the top of `build/geo.py` into `build/data/` and run `python3 build/geo.py`.
