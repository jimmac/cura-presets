# Copyright (c) 2026 cura-presets
# Cura is released under the terms of the LGPLv3 or higher.

import os

from UM.Logger import Logger
from UM.OutputDevice.OutputDevicePlugin import OutputDevicePlugin

from . import K1Client
from .K1OutputDevice import K1OutputDevice


class K1OutputDevicePlugin(OutputDevicePlugin):
    """Registers the "Upload to K1" and "Print on K1" output devices."""

    def __init__(self):
        super().__init__()
        self._devices = []

    @staticmethod
    def _data_dir():
        # <data>/cura/<version>/plugins/K1OutputDevice -> <data>/cura/<version>
        return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

    def start(self):
        data_dir = self._data_dir()
        config = K1Client.load_config(data_dir)
        host = config["host"]
        name = config.get("name") or "Creality K1"
        Logger.log("i", "K1 output device using %s (HTTP %s, websocket %s)",
                   host, config["port"], config["ws_port"])

        self._devices = [
            K1OutputDevice("k1_upload", name, host, config["port"], config["ws_port"],
                           print_after_upload=False),
            K1OutputDevice("k1_print", name, host, config["port"], config["ws_port"],
                           print_after_upload=True),
        ]
        for device in self._devices:
            self.getOutputDeviceManager().addOutputDevice(device)

    def stop(self, store_data=True):
        for device in self._devices:
            self.getOutputDeviceManager().removeOutputDevice(device.getId())
        self._devices = []
