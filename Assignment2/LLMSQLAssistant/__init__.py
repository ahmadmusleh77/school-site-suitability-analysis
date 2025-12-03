# -*- coding: utf-8 -*-
"""
QGIS Plugin initialization.
"""

def classFactory(iface):
    from .LLMSQLAssistant import LLMSQLAssistantPlugin
    return LLMSQLAssistantPlugin(iface)
