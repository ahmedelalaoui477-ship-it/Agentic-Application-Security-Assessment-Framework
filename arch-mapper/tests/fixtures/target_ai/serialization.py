"""Safe deserialization fixtures for the surface scanner."""

import yaml


def load_safe(blob):
    return yaml.safe_load(blob)


def load_safe_loader(blob):
    return yaml.load(blob, Loader=yaml.SafeLoader)
