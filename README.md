# sudoku-solver

Solves Sudoku puzzles

## Configure

Configure via environment variables:

| Variable    | Description                            | Default              |
|-------------|----------------------------------------|----------------------|
| `PORT`      | HTTP listening port                    | `8080`               |
| `LOG_LEVEL` | Log level (debug, info, warn, error)   | `info`               |
| `LOG_FILE`  | Log path (set to `""` to turn off)     | `sudoku-solver.log`  |

CLI flags:

| Flag            | Description               |
|-----------------|---------------------------|
| `-q`, `--quiet` | Disable logging to stderr |

## Run with Podman / Docker

Pull and run the pre-built image:

```sh
podman compose up -d
```

## Contributing

### Setup

Install the following before contributing:

| Dependency                                                           | Install                          | Purpose                         |
|----------------------------------------------------------------------|----------------------------------|---------------------------------|
| [Go](https://go.dev/) 1.23+                                          | `brew install go`                | Build and test                  |
| [Podman](https://podman.io/)                                         | `brew install podman`            | Container builds and runs       |
| [golangci-lint](https://golangci-lint.run/)                          | `brew install golangci-lint`     | Go linting                      |
| [vale](https://vale.sh/)                                             | `brew install vale && vale sync` | Markdown prose linting          |
| [markdownlint-cli2](https://github.com/DavidAnson/markdownlint-cli2) | `brew install markdownlint-cli2` | Markdown formatting and linting |
| [Tesseract](https://github.com/tesseract-ocr/tesseract)              | `brew install tesseract`         | OCR digit recognition           |

### Build

Build the CLI binary:

```sh
export CGO_CPPFLAGS="-I$(brew --prefix leptonica)/include -I$(brew --prefix tesseract)/include"
export CGO_LDFLAGS="-L$(brew --prefix leptonica)/lib -L$(brew --prefix tesseract)/lib -lleptonica -ltesseract"
go build -o sudoku-solver ./cmd/sudoku-solver
```

Build and run the Docker image:

```sh
podman compose -f docker-compose.build.yaml up -d --build
```

### Lint

```sh
golangci-lint run ./...
vale *.md
markdownlint-cli2 "**/*.md"
markdownlint-cli2 --fix "**/*.md"
```

### Test

```sh
go test ./...
```

### Hint script

`scripts/hint_solver.py` is a standalone Python 3 script with no dependencies.
It explains the next logical step for a puzzle, the way a person would solve it.
The Go app doesn't call it; it's a reference for the human-style solving logic.

```sh
# Show the next step
python3 scripts/hint_solver.py 634001075928457361007300408245708000390504782870900504002003049009045000483000150

# Apply your pencil marks first, then show the next step
python3 scripts/hint_solver.py GRID --notes notes.json

# Apply steps until the puzzle is solved or stuck
python3 scripts/hint_solver.py GRID --solve
```

- `GRID` is 81 digits read row by row, with `0` or `.` for an empty cell
- `notes.json` maps cells to pencil marks, such as `{"r1c3": "789"}`
- Cells are named `rXcY`, row and column counted from 1 at the top left
- Each technique is its own function, named after it, with comments on the
  idea, how to spot it by hand, and why it's safe, so you can read the script
  to learn
- Techniques, simplest first: naked single, hidden single, pointing, claiming,
  naked pair, hidden pair, naked triple, naked quad, hidden triple, hidden quad,
  X-wing, finned X-wing, 2-string kite, XY-wing, XYZ-wing, W-wing, swordfish,
  finned swordfish, simple colouring, unique rectangle (types 1 to 4), Sue de
  Coq, 3D Medusa, ALS-XZ, alternating inference chain, cell forcing chain, and
  what-if contradiction
- Unique rectangles assume the puzzle has exactly one solution

### Playing guide

[docs/playing-guide.md](docs/playing-guide.md) reviews a recorded game in
standard Sudoku terms and sets out a step-by-step method for solving faster,
with fewer taps.

### Logging

- Logging uses the OpenTelemetry Logs SDK directly
- By default, logs are written to both stderr and `sudoku-solver.log`
- Use `-q` / `--quiet` to turn off stderr output
- Set `LOG_FILE=""` to turn off file logging

## Purpose

- To test / validate user experience of cutting edge AI dev tools, hopefully on mobile, without having to sit at my desk, or use a computer
- To understand the code, in a way that I can follow, learn from, and repeat myself manually when playing without running this app
- To learn and practice current best practices, especially around observability

## Inputs

- Screenshot of an unsolved Sudoku puzzle

## Outputs

- Image of the solved Sudoku puzzle
