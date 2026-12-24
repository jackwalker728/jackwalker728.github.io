"""Builds every model of the world: python tools/world/build_all.py [file.blend]
Writes assets/world/world.pack (what the site loads) and, if a name is given, a Blender file with every model laid out on a grid."""
import sys
from kit import *
import m_trees, m_nature, m_build, m_life

m_trees.trees()
m_nature.plants()
m_nature.rocks()
m_nature.cliffs()
m_build.build(); m_life.life()
export(os.path.join(OUT, "world.pack"))
if len(sys.argv) > 1: save_blend(sys.argv[1])
