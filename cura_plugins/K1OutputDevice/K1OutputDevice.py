# Copyright (c) 2026 cura-presets
# Cura is released under the terms of the LGPLv3 or higher.

import io
import os
import threading

from PyQt6.QtCore import QBuffer, QIODevice

from UM.Application import Application
from UM.FileHandler.FileWriter import FileWriter
from UM.FileHandler.WriteFileJob import WriteFileJob
from UM.Logger import Logger
from UM.Message import Message
from UM.OutputDevice import OutputDeviceError
from UM.OutputDevice.OutputDevice import OutputDevice
from UM.i18n import i18nCatalog

from . import K1Client

catalog = i18nCatalog("cura")


class K1OutputDevice(OutputDevice):
    """An OutputDevice that uploads the sliced G-code to a Creality K1."""

    def __init__(self, device_id, name, host, port, ws_port, print_after_upload):
        super().__init__(device_id)

        self._host = host
        self._port = port
        self._ws_port = ws_port
        self._print_after_upload = print_after_upload
        self._writing = False
        self._stream = None
        self._thumbnail_block = ""

        self.setName(name)
        if print_after_upload:
            self.setShortDescription(catalog.i18nc("@action:button", "Print on K1"))
            self.setDescription(
                catalog.i18nc("@info:tooltip", "Upload the G-code to {0} and start printing").format(host)
            )
            self.setIconName("print")
            self.setPriority(0)
        else:
            self.setShortDescription(catalog.i18nc("@action:button", "Upload to K1"))
            self.setDescription(
                catalog.i18nc("@info:tooltip", "Upload the G-code to {0} without starting the print").format(host)
            )
            self.setIconName("document-save")
            self.setPriority(1)

    def requestWrite(self, nodes, file_name=None, limit_mimetypes=False, file_handler=None,
                     filter_by_machine=False, **kwargs):
        if self._writing:
            raise OutputDeviceError.DeviceBusyError()

        if file_handler:
            file_formats = file_handler.getSupportedFileTypesWrite()
        else:
            file_formats = Application.getInstance().getMeshFileHandler().getSupportedFileTypesWrite()

        if filter_by_machine:
            container = Application.getInstance().getGlobalContainerStack().findContainer({"file_formats": "*"})
            machine_formats = [entry.strip() for entry in container.getMetaDataEntry("file_formats").split(";")]
            by_mime = {entry["mime_type"]: entry for entry in file_formats}
            file_formats = [by_mime[mime] for mime in machine_formats if mime in by_mime]

        if not file_formats:
            raise OutputDeviceError.WriteRequestFailedError(
                catalog.i18nc("@info:status", "There are no file formats available to write with.")
            )

        # G-code is the only thing the printer understands; prefer it over UFP/3MF.
        preferred = file_formats[0]
        for entry in file_formats:
            if entry["mime_type"] == "text/x-gcode":
                preferred = entry
                break

        if file_handler is not None:
            writer = file_handler.getWriterByMimeType(preferred["mime_type"])
        else:
            writer = Application.getInstance().getMeshFileHandler().getWriterByMimeType(preferred["mime_type"])
        if writer is None:
            raise OutputDeviceError.WriteRequestFailedError(
                catalog.i18nc("@info:status", "No writer found for {0}.").format(preferred["mime_type"])
            )

        if file_name is None:
            file_name = self._automaticFileName(nodes)
        download_name = K1Client.safe_filename(file_name)

        thumbnail = self._snapshot_block()
        mode = preferred["mode"]

        self._stream = io.StringIO()
        job = WriteFileJob(writer, self._stream, nodes, mode, {"mime_type": preferred["mime_type"]})
        job.setFileName(download_name)
        job.finished.connect(self._onWriteJobFinished)
        job.setAddToRecentFiles(True)

        message = Message(
            catalog.i18nc("@info:progress", "Preparing G-code for {0}…").format(self.getName()),
            0, False, -1, catalog.i18nc("@info:title", "Uploading"),
        )
        message.show()
        job.setMessage(message)

        # Keep the block around for the upload thread.
        self._thumbnail_block = thumbnail

        self._writing = True
        self.writeStarted.emit(self)
        job.start()

    def _automaticFileName(self, nodes):
        from UM.Scene.Iterator.BreadthFirstIterator import BreadthFirstIterator
        for root in nodes:
            for child in BreadthFirstIterator(root):
                if child.getMeshData() and child.getName():
                    return child.getName()
        return "print"

    def _snapshot_block(self):
        """Render the build plate to a 96x96 PNG for the K1 file list.

        The printer ignores Cura's Marlin ``; thumbnail begin`` block, so the
        upload has to carry a Creality ``; png begin 96*96`` block as well.
        """

        try:
            from cura.Snapshot import Snapshot

            image = Snapshot.snapshot(96, 96)
            if image is None or image.isNull():
                return ""
            buffer = QBuffer()
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            if not image.save(buffer, "PNG"):
                return ""
            png = bytes(buffer.data())
            buffer.close()
            return K1Client.creality_thumbnail_block(png, 96)
        except Exception:
            Logger.logException("w", "Could not create a K1 thumbnail; uploading without one")
            return ""

    def _onWriteJobFinished(self, job):
        self._writing = False
        stream = self._stream
        self._stream = None
        error = job.getError()
        gcode = stream.getvalue() if stream is not None else ""
        if stream is not None:
            stream.close()

        if error or not gcode:
            self.writeError.emit(self)
            Message(
                catalog.i18nc("@info:status", "Could not prepare G-code: {0}").format(str(error or "empty output")),
                title=catalog.i18nc("@info:title", "Upload failed"),
                message_type=Message.MessageType.ERROR,
            ).show()
            return

        name = job.getFileName()
        payload = (self._thumbnail_block + K1Client.strip_creality_thumbnail(gcode)).encode("utf-8")
        thread = threading.Thread(target=self._upload, args=(name, payload), daemon=True)
        thread.start()

    def _upload(self, name, payload):
        ok, detail = K1Client.upload_gcode(self._host, self._port, name, payload)
        if not ok:
            self.writeError.emit(self)
            Message(
                catalog.i18nc("@info:status", "Upload to {0} failed: {1}").format(self._host, detail),
                title=catalog.i18nc("@info:title", "Upload failed"),
                message_type=Message.MessageType.ERROR,
            ).show()
            return

        if self._print_after_upload:
            started, print_detail = K1Client.start_print(self._host, self._ws_port, name)
            if not started:
                self.writeError.emit(self)
                Message(
                    catalog.i18nc("@info:status",
                                  "Uploaded {0}, but starting the print failed: {1}").format(name, print_detail),
                    title=catalog.i18nc("@info:title", "Print not started"),
                    message_type=Message.MessageType.WARNING,
                ).show()
                return
            text = catalog.i18nc("@info:status", "Started printing {0} on {1}.").format(name, self.getName())
        else:
            text = catalog.i18nc("@info:status", "Uploaded {0} to {1}. Start it from the printer.").format(
                name, self.getName()
            )

        self.writeFinished.emit(self)
        self.writeSuccess.emit(self)
        Message(
            text,
            title=catalog.i18nc("@info:title", "Upload complete"),
            message_type=Message.MessageType.POSITIVE,
        ).show()
