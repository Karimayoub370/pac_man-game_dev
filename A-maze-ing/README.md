*This project has been created as part of the 42 curriculum by ztafjout && aykarim*

# A-Maze-ing

A Python maze generation and solving library with multiple algorithms, interactive display, and configurable output.

## Description

This project implements a maze generator in Python that takes a configuration file, generates a maze (perfect or imperfect), and writes it to a file using a hexadecimal wall representation. It provides visual representation of the maze and organizes code so that generation logic can be reused in future projects.

### Goal

Create a maze generator that:
- Takes a configuration file defining maze parameters
- Generates a random but reproducible maze using seeds
- Supports perfect mazes (single path between entry and exit)
- Writes output in hexadecimal format
- Provides visual display with solution path
- Includes a hidden "42" pattern in larger mazes

## Instructions

### Installation

```bash
make install
```

### Running

```bash
make run
# or
python3 a_maze_ing.py config.txt
```

### Debugging

```bash
make debug
```

### Cleaning

```bash
make clean
```

### Linting

```bash
make lint        # Standard checks
make lint-strict # Strict mode
```

### Building Package

```bash
make build
```

This creates:
- `mazegen-1.0.0-py3-none-any.whl`
OR
- `mazegen-1.0.0.tar.gz`

## Configuration File

Create a config file (e.g., `config.txt`):

```ini
WIDTH=20
HEIGHT=15
ENTRY=0,0
EXIT=19,14
OUTPUT_FILE=maze.txt
PERFECT=True
SEED=42
ALGORITHM=dfs
DISPLAY=ascii
SOLVER=bfs
ANIMATE=False
```

| Parameter | Description | Default |
|-----------|-------------|---------|
| WIDTH | Maze width (cells) | 20 |
| HEIGHT | Maze height (cells) | 15 |
| ENTRY | Entry position (col,row) | 0,0 |
| EXIT | Exit position (col,row) | width-1,height-1 |
| OUTPUT_FILE | Output file path | maze.txt |
| PERFECT | Perfect maze (no loops) | True |
| SEED | Random seed | random |
| ALGORITHM | Generation algo (dfs/bfs/dijkstra) | dfs |
| DISPLAY | Display mode (ascii/unicode/none) | ascii |
| SOLVER | Solver algorithm (bfs/dfs/dijkstra) | bfs |
| ANIMATE | Animate solving | False |

## Maze Generation Algorithm

### Choice: DFS (Depth-First Search) with Recursive Backtracker

DFS was chosen because:
1. **Efficient**: O(V+E) time complexity where V is vertices and E is edges
2. **Perfect mazes**: Naturally creates perfect mazes (exactly one path between any two points)
3. **Simple implementation**: Easy to understand and maintain
4. **Memory efficient**: Uses O(V) stack space

The algorithm works by:
1. Starting at entry cell
2. Randomly selecting unvisited neighbors
3. Carving walls to connected cells
4. Backtracking when no unvisited neighbors remain

## Reusable Code

The maze generation logic is packaged as `mazegen` for reuse.

### Basic Example

```python
from mazegen import MazeGenerator
from mazegen.solver import solve_bfs, solve_dfs, solve_dijkstra, get_path_cells
from mazegen_io import write_output, read_output
from PARSER import parse_config
from PARSER.display import render_plain


    gen = MazeGenerator(
        width=10,
        height=10,
        entry=(0, 0),
        exit_coord=(9, 9),
        seed=42,
        perfect=True,
        algorithm="dfs"
    )
    gen.generate()

# Access properties
print(gen.grid)       # 2D list of wall bits
print(gen.solution)   # Solution path string (e.g., "EEEENNWS...")
```

### Solver Functions

```python
from mazegen.solver import solve_bfs, solve_dfs, solve_dijkstra, get_path_cells
```

### File I/O

```python
from mazegen_io import write_output, read_output
```

## Resources

- Graph Theory: Spanning Trees and Perfect Mazes
- Algorithm: Recursive Backtracker (DFS)
- Wikipedia: Maze generation algorithms
- PEP 257: Docstring Conventions
- mypy: Static type checking for Python

## AI Usage

AI was used for:
- Code documentation and type hints
- README structure and content
- Package build configuration (pyproject.toml)
- Debugging lint errors

All generated code was reviewed and understood before integration.

## Team

- **Project Lead**: ztafjout - Implemented core maze generation, solvers.
- **second member**: aykarim - Implemented parsing and display
### Development Approach

1. **Planning**: Analyzed requirements, chose DFS algorithm
2. **Implementation**: Built maze generator, solver, display modules
3. **Testing**: Created test mazes, verified output format
4. **Refinement**: Fixed lint errors, added type hints
5. **Packaging**: Created pip-installable package

### What Worked Well

- DFS algorithm naturally produces perfect mazes
- Modular design allows easy reuse
- Hex output format is compact and easy to parse

### Potential Improvements

- Add more generation algorithms (Prim's, Kruskal's)
- Add animation during generation
- Support graphical display with MiniLibX
