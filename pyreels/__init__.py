"""PyReels core — AI-operable 3D & 2D video engine, no GL context at import time."""
from .render import Renderer
from .shaders import ShaderLibrary, Material
from .scene import Graph, Node, History, Edit, Group

__version__ = "1.5.1"
