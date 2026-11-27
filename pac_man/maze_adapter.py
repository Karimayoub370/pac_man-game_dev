from mazegenerator import MazeGenerator

# Create a simple 20x20 maze
maze_gen = MazeGenerator(size=(20,20))

# Get the maze structure
maze_grid = maze_gen.maze
shortest_path = maze_gen.shortest_path

print(f"Maze dimensions: {len(maze_grid[0])}x{len(maze_grid)}")
print(f"Entry: {maze_gen.maze_entry}, Exit: {maze_gen.maze_exit}")
print(f"Shortest path length: {len(shortest_path)}")
print(shortest_path)



try:
    import sys
    from mazegenerator import MazeGenerator
except Exception as e:
    print("Importing Mazegenerator problem",file=sys.stderr)
    print(e,file=sys.stderr)
    sys.exit(1)


class MazeAdapter(MazeGenerator):
    def __init__(self,width:int,heigth:int)->None:
        self.Maze = MazeGenerator(size=(width,heigth))