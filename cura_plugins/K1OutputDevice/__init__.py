# Copyright (c) 2026 cura-presets
# Cura is released under the terms of the LGPLv3 or higher.

from . import K1OutputDevicePlugin


def getMetaData():
    return {}


def register(app):
    return {"output_device": K1OutputDevicePlugin.K1OutputDevicePlugin()}
