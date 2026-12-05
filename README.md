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
```
bin/build-html
open srs.html
```

### Art

Monster art comes from freely licensed [OpenGameArt](https://opengameart.org)
packs; see [assets/CREDITS.md](assets/CREDITS.md). To change which sprites are
used, edit the tables in `bin/import-art` and run it. Open
`assets/preview.html` to compare the available styles.
