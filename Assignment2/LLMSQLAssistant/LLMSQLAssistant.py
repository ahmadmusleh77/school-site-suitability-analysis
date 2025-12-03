# -*- coding: utf-8 -*-
import os

from qgis.PyQt.QtWidgets import QAction
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtCore import Qt

from .ollama_chat_dockwidget import LLMSQLAssistantDockWidget


class LLMSQLAssistantPlugin(object):
    """
    Main QGIS plugin class.
    """

    def __init__(self, iface):
        """
        :param iface: An interface instance that will be passed to this class
                      which provides the hook by which you can manipulate the QGIS
                      application at run time.
        """
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.dockwidget = None
        self.action = None

    def initGui(self):
        icon_path = os.path.join(self.plugin_dir, "icon.png")
        icon = QIcon(icon_path) if os.path.exists(icon_path) else QIcon()
        self.action = QAction(icon, "LLM SQL Assistant", self.iface.mainWindow())
        self.action.setCheckable(True)
        self.action.triggered.connect(self.toggle_dockwidget)

        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu("&LLM SQL Assistant", self.action)

    def unload(self):
        if self.action:
            self.iface.removePluginMenu("&LLM SQL Assistant", self.action)
            self.iface.removeToolBarIcon(self.action)
        if self.dockwidget:
            self.iface.removeDockWidget(self.dockwidget)
            self.dockwidget = None

    def toggle_dockwidget(self, checked):
        if checked:
            if not self.dockwidget:
                self.dockwidget = LLMSQLAssistantDockWidget(self.iface.mainWindow())
            self.iface.addDockWidget(Qt.RightDockWidgetArea, self.dockwidget)
            self.dockwidget.show()
        else:
            if self.dockwidget:
                self.dockwidget.close()
