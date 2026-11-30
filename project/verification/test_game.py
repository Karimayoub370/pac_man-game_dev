import contextlib
import io
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pacman.config import Config, LevelConfig, load_config
from pacman.engine import Engine, Ghost
from pacman.maze import Maze, generate
from pacman.scores import ScoreStore
from pacman.canvas import Canvas
from pacman.renderer import Renderer


def fixture(w=3, h=3, seed=1):
    grid = tuple(tuple((1 if y==0 else 0) | (2 if x==2 else 0) |
                       (4 if y==2 else 0) | (8 if x==0 else 0)
                       for x in range(3)) for y in range(3))
    return Maze(grid, frozenset((x,y) for y in range(3) for x in range(3)),
                (1,1), ((0,0),(2,0),(0,2),(2,2)))

class GameTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.config = Config((LevelConfig(),)*10, self.path/'scores.json')
        self.game = Engine(self.config, fixture)
        self.game.start_game()
        self.game.frozen = True
    def tick(self, seconds):
        for _ in range(round(seconds*60)): self.game.update(1/60)
    def config_file(self, data):
        p=self.path/'test.json'; p.write_text(data); return p
    def test_defaults_and_comments(self):
        c=load_config(self.config_file('# hi\n{"highscore_filename":"scores#1.json"}'))
        self.assertEqual(len(c.levels),10); self.assertEqual(c.lives,3)
        self.assertEqual(c.highscore_filename.name,'scores#1.json')
    def test_bad_values(self):
        c=load_config(self.config_file(json.dumps({'levels':[{'width':True,'height':999}],
            'lives':-4,'seed':0,'points_per_ghost':True,'level_max_time':float('inf')})))
        self.assertEqual(c.levels[0].width,19); self.assertEqual(c.levels[0].height,25)
        self.assertEqual(c.lives,1); self.assertEqual(c.seed,1)
        self.assertEqual(c.points_per_ghost,200)
    def test_bad_json(self):
        with self.assertRaises(ValueError): load_config(self.config_file('{'))
    def test_bad_root(self):
        self.assertEqual(len(load_config(self.config_file('[]')).levels),10)
    def test_missing_file(self):
        with self.assertRaises(OSError): load_config(self.path/'missing.json')
    def test_wall_bounds(self):
        self.game.player=(0,0); self.game.heading=0; self.game.handle_input(0)
        self.tick(.15); self.assertEqual(self.game.player,(0,0))
    def test_buffered_turn(self):
        self.game.player=(1,0); self.game.heading=1; self.game.handle_input(0)
        self.tick(.15); self.assertEqual(self.game.player,(2,0))
    def test_pickup_once(self):
        self.game.player=(1,0); self.game._collect(); self.game._collect()
        self.assertEqual(self.game.score,10)
    def test_power_before_collision(self):
        self.game.player=(1,0); self.game.heading=3; self.game.requested=3
        self.game.grace=0; self.tick(.15)
        self.assertEqual(self.game.score,260); self.assertEqual(self.game.lives,3)
        self.assertGreater(self.game.ghosts[0].respawn,0)
    def test_ghost_flee_chase(self):
        self.game.player=(0,1); self.game.ghosts=[Ghost((1,1),(2,2))]
        self.game._move_ghosts(); self.assertEqual(self.game.ghosts[0].cell,(0,1))
        self.game.ghosts[0].cell=(1,1); self.game.power_left=8
        self.game._move_ghosts(); self.assertNotEqual(self.game.ghosts[0].cell,(0,1))
    def test_respawn_delay(self):
        self.game.ghosts=[Ghost((0,0),(0,0),5)]
        self.tick(1); self.assertAlmostEqual(self.game.ghosts[0].respawn,4)
        self.assertEqual(self.game.ghosts[0].cell,(0,0))
    def test_one_life_lost(self):
        self.game.grace=0; self.game.ghosts=[Ghost((1,1),(0,0)) for _ in range(4)]
        self.tick(1/60); self.assertEqual(self.game.lives,2)
        self.assertEqual(self.game.player,(1,1))
    def test_edge_swap(self):
        self.game.player=(1,1); self.game.heading=self.game.requested=1
        self.game.ghosts=[Ghost((2,1),(2,2))]; self.game.grace=0
        self.game.frozen=False; self.game.player_clock=.14; self.game.ghost_clock=.22
        with patch.object(self.game, '_move_ghosts', side_effect=lambda: setattr(self.game.ghosts[0],'cell',(1,1))):
            self.tick(1/60)
        self.assertEqual(self.game.lives,2)
    def test_defeat(self):
        self.game.lives=1; self.game.grace=0
        self.game.ghosts=[Ghost((1,1),(0,0))]
        self.tick(1/60); self.assertEqual(self.game.status,'game_over')
    def test_pause(self):
        self.game.power_left=8; self.game.pause(); state=self.game.get_state()
        self.tick(30); self.assertEqual(state,self.game.get_state())
        self.game.resume(); self.tick(.1); self.assertLess(self.game.time_left,180)
    def test_timeout(self):
        self.game.time_left=.01; self.tick(1/60)
        self.assertEqual(self.game.status,'game_over')
    def test_cheat_gate_and_reset(self):
        self.game.apply_cheat('skip'); self.assertEqual(self.game.level,0)
        self.game.apply_cheat('toggle'); self.game.apply_cheat('life')
        self.game.apply_cheat('invincible'); self.game.apply_cheat('speed')
        self.assertEqual(self.game.lives,4); self.assertTrue(self.game.invincible)
        self.game.start_game(); self.assertFalse(self.game.cheats); self.assertFalse(self.game.fast)
    def test_progression(self):
        self.game.score=123; self.game.lives=2
        self.game.pellets.clear(); self.game.powers.clear(); self.tick(1/60)
        self.assertEqual(self.game.level,1); self.assertEqual(self.game.score,123)
        self.assertEqual(self.game.lives,2)
        self.game.apply_cheat('toggle')
        for _ in range(9): self.game.apply_cheat('skip')
        self.assertEqual(self.game.status,'victory')
    def test_snapshot_detached(self):
        snap=self.game.get_state(); self.game.pellets.clear()
        self.assertTrue(snap.pellets)
    def test_partitioned_time(self):
        a=Engine(self.config,fixture); b=Engine(self.config,fixture)
        a.start_game(); b.start_game(); a.frozen=b.frozen=True
        for _ in range(60): a.update(1/60)
        for _ in range(10): b.update(.1)
        self.assertEqual(a.get_state(),b.get_state())
    def test_seed_and_global_rng(self):
        before=random.getstate(); a=generate(19,15,42)
        self.assertEqual(before,random.getstate())
        self.assertEqual(a,generate(19,15,42))
    def test_generation_failures(self):
        with patch('pacman.maze.MazeGenerator',side_effect=RuntimeError('broken')):
            with self.assertRaisesRegex(ValueError,'broken'): generate(19,15,42)
        with patch.object(self.game,'provider',side_effect=ValueError('broken')):
            with self.assertRaises(ValueError): self.game.advance()
        self.assertEqual(self.game.status,'menu')
    def test_board_roundtrip(self):
        store=ScoreStore(self.config.highscore_filename)
        for i in range(11): store.add(f'P{i}',i)
        again=ScoreStore(self.config.highscore_filename)
        self.assertEqual(len(again.entries),10)
        self.assertEqual(again.entries[0].score,10)
    def test_bad_names_and_scores(self):
        store=ScoreStore(self.config.highscore_filename)
        for name,score in [('',0),('          ',0),('toolongname1',0),('bad!',0),('ok',-1),('ok',True)]:
            with self.assertRaises(ValueError): store.add(name,score)
    def test_corrupt_scores(self):
        self.config.highscore_filename.write_text('{')
        self.assertEqual(ScoreStore(self.config.highscore_filename).entries,())
    def test_atomic_failure(self):
        store=ScoreStore(self.config.highscore_filename); store.add('before',5)
        old=self.config.highscore_filename.read_bytes()
        with patch('pacman.scores.os.replace',side_effect=OSError('disk failure')):
            with self.assertRaises(OSError): store.add('after',10)
        self.assertEqual(self.config.highscore_filename.read_bytes(),old)
        self.assertEqual(store.entries[0].name,'before')
        self.assertFalse(list(self.path.glob('.scores-*')))
    def test_pixel_formats(self):
        for fmt,expected in [(0,bytes((0,255,255,255))),(1,bytes((255,255,255,0)))]:
            canvas=Canvas(3,3,16,fmt); canvas.rect(-1,-1,2,2,0xFFFF00)
            self.assertEqual(canvas.data[:4],expected); self.assertEqual(len(canvas.data),48)
    def test_all_screens(self):
        renderer=Renderer(Canvas(900,720,3600,0))
        for status in ['menu','playing','paused','victory','game_over']:
            self.game.status=status
            for view in ['menu','scores','instructions']:
                self.assertTrue(renderer.draw(self.game.get_state(),view,0,'test',[],'',1))

if __name__=='__main__':
    import logging
    logging.disable(logging.CRITICAL)
    unittest.main(verbosity=1)
