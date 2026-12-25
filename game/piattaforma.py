"""Su che macchina si gioca, per le poche cose che cambiano.

Il gioco e' uno solo. Sull'iPad pero' non c'e' il mouse, non c'e' una tastiera
finche' qualcuno non la chiede, non c'e' una finestra da allargare e non c'e'
Panda3D: chi deve saperlo lo chiede qui, invece di guardare `sys.platform` in
dieci posti diversi.

`APEX_COME_IPAD=1` fa comportare il gioco come sull'iPad anche su un computer
(tocco, tastiera, niente 3D): serve a provare senza averne uno in mano.
"""
from __future__ import annotations

import os
import sys

IOS = sys.platform == "ios"
COME_IPAD = IOS or os.environ.get("APEX_COME_IPAD") == "1"
