"""views -- the macro's integration views and the checks that hold them to one pin list.

The behavioural Verilog model template (``sram_256x32.v``) and its
self-checking bench (``tb_sram_256x32.v``), the pin-list validator
``check_pinlist.py`` and its tests live here; the generated LEF abstract and
Liberty views land beside them once the macro exists. This file makes the
directory a package so ``unittest discover`` and ``pytest`` run from the
repository root find ``test_check_pinlist.py``. See ``README.md`` next to it.
"""
