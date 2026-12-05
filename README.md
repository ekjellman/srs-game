[![](https://travis-ci.org/ekjellman/srs-game.svg?branch=master)](https://travis-ci.org/ekjellman/srs-game)

# srs-game

An RPG you play with only the arrow keys! :arrow_backward: :arrow_up_small: :arrow_down_small: :arrow_forward:

## Quick Start

### Set up Conda environment
```
conda env create
source activate srs-game
```

### Run tests
```
bin/unit-tests
```

### Play the game

#### Desktop version
```
bin/play-game
```

#### Browser version

The browser version runs the Python game engine itself, via
[Pyodide](https://pyodide.org), with a UI written in TypeScript. Building it
needs [Node.js](https://nodejs.org):
```
cd web
npm install
npm run build
cd ..
python3 -m http.server
```
Then open http://localhost:8000/web/. `npm test` (in `web`) checks that the
engine plays exactly the same in Pyodide as in CPython.

The older Transcrypt port is still available:
```
bin/build-html
open srs.html
```

### Art

Art comes from freely licensed [OpenGameArt](https://opengameart.org) packs;
see [assets/CREDITS.md](assets/CREDITS.md). To change which art is used, edit
the tables in `bin/import-art` and run it (it needs [uv](https://docs.astral.sh/uv/),
which supplies Pillow). Open `assets/preview.html` to see all the art and
compare the available styles. The game's views name art by key (see
`views.art_keys`), so UIs can map each key to a file in any style.
