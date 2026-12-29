import os
import unittest
from pathlib import Path
from unittest import mock

from custodius import config


class WorkFolder(unittest.TestCase):
    def load(self, **env):
        settings = {"CUSTODIUS_LIBRARY": "/library", "CUSTODIUS_DATA": "/data", **env}
        env_file = mock.patch.object(config, "_load_env_file")
        with env_file, mock.patch.dict(os.environ, settings, clear=True):
            return config.load()

    def test_defaults_to_the_state_folder(self):
        self.assertEqual(self.load().images, Path("/data/images"))
        self.assertEqual(self.load(CUSTODIUS_WORK="").discs, Path("/data/discs"))

    def test_can_be_somewhere_else(self):
        loaded = self.load(CUSTODIUS_WORK="/work")
        self.assertEqual(loaded.images, Path("/work/images"))
        self.assertEqual(loaded.discs, Path("/work/discs"))
        self.assertEqual(loaded.state_file, Path("/data/state.json"))
