"""Reference implementation of the tariff table and pricing rules.

Pure Python, no Home Assistant. Consumers such as ZEPHYR copy this package
as a whole (vendoring) and run the published test vectors against it.
No required dependencies. ``jsonschema`` is optional: with it, tables
are checked against the full JSON Schema; without it, basic checks run.
"""

__version__ = "0.11.0"
