# Make your own version

You want a Christmas edition, a summer night or a different building? The whole map is code, so most changes are a line or two.

## 1. Get it running

You need Windows, [Git](https://git-scm.com) and [Python 3.10 or newer](https://www.python.org). In PowerShell:

```powershell
git clone https://github.com/wolffileseu/wf_falkenstein
cd wf_falkenstein
powershell -ExecutionPolicy Bypass -File tools/setup.ps1
```

The setup downloads the compiler, the editor, ET: Legacy, Blender and the Python packages into `_tools/`. Nothing is installed outside the folder.

## 2. Give it your own name

Do this first. Two maps with the same file names in `etmain` disturb each other. The name may have up to 14 characters: small letters, digits and `_`.

```powershell
_tools\venv\Scripts\python tools/rename.py wf_uplink_xmas "Operation: Xmas"
```

Keep the title short, up to 21 characters: longer ones run over the frame of the loading screen. The text of the note there is `BRIEFING` in `generators/mapscript.py`; `python tools/loadnote.py` draws it and checks that everything fits.

## 3. Build

```powershell
powershell -ExecutionPolicy Bypass -File tools/build.ps1          # preview, a few minutes
powershell -ExecutionPolicy Bypass -File tools/build.ps1 -Final   # with the full light
_tools\venv\Scripts\python tools/tracemap.py                      # after changes of roofs or terrain: keeps the rain outdoors
_tools\venv\Scripts\python generators/bots.py                     # ways for the bots
powershell -ExecutionPolicy Bypass -File tools/pack.ps1           # the pk3, in dist/
```

A double click on `tools/editor.cmd` shows the map in NetRadiant. That is a copy to look at: the `.map` is written by the generators. For things you build by hand, save **only your own parts** (select them, *File > Save selected*) as a `.map` in `manual/`; the build mixes them in.

## 4. Ideas for a Christmas edition

| What | Where |
|---|---|
| Snow instead of rain | `generators/build_map.py`, `atmosphere`: `T=SNOW` instead of `T=RAIN`; the rain sounds are in `generators/ambience.py` |
| White ground | the pictures `grass_p.jpg`, `dirt_p.jpg` and `rock_p.jpg` in `src/textures/`, used by the terrain in `generators/shaders.py` |
| Snow on the trees | `foliage.tga` in `src/models/mapobjects/`, or the models in `blender/nature.blend` |
| Fairy lights and presents | `string_lights.md3` exists already, see `generators/eggs.py` for how things are placed |
| Colour of the lamps | `generators/lighting.py` |
| Texts and objectives | `generators/gameplay.py` and `generators/mapscript.py` |
| Version number | `VERSION` in `generators/layout.py` |

Useful checks in `tools/`: `geocheck.py` (gaps, floating or overlapping things), `navcheck.py` (can everything be reached), `coplanar.py` (faces on top of each other), `playtest.py` (plays the objectives), `test260.py` (the original 2.60b, needs your own copy of the game).

## 5. Before you publish

- Keep [CREDITS.md](../CREDITS.md) and `docs/sound_credits.txt` with your map. Some sounds require that their authors are named.
- The license is [CC BY-NC-SA 4.0](../LICENSE): name the author, no commercial use, publish your version under the same license.
- Say that your map is based on "Operation: Uplink" by wahke for Wolffiles.eu, and add your own name.
- The logos of the mods and the levelshots on the walls belong to their makers.
- Never commit or publish files from the `pak*.pk3` of the game.
