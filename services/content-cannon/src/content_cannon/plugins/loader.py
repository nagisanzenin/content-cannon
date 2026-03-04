"""Plugin discovery via entry_points and directory scanning."""

import importlib
import pkgutil
from importlib.metadata import entry_points
from pathlib import Path
from typing import Optional

from content_cannon.adapters.base import BaseAdapter


ENTRY_POINT_GROUP = "content_cannon.adapters"


def discover_entry_point_plugins() -> dict[str, type[BaseAdapter]]:
    """Discover external plugins registered via entry_points.

    Returns:
        Dict of platform_name -> adapter class.
    """
    plugins: dict[str, type[BaseAdapter]] = {}

    try:
        eps = entry_points(group=ENTRY_POINT_GROUP)
        for ep in eps:
            try:
                adapter_cls = ep.load()
                if (
                    hasattr(adapter_cls, "platform_name")
                    and adapter_cls.platform_name
                    and isinstance(adapter_cls, type)
                    and issubclass(adapter_cls, BaseAdapter)
                ):
                    plugins[adapter_cls.platform_name] = adapter_cls
            except Exception:
                continue
    except Exception:
        pass

    return plugins


def discover_directory_plugins(
    plugin_dir: Path,
) -> dict[str, type[BaseAdapter]]:
    """Discover adapter plugins from a directory of Python files.

    Each file should have an `Adapter` class that subclasses BaseAdapter.

    Args:
        plugin_dir: Directory to scan for plugin modules.

    Returns:
        Dict of platform_name -> adapter class.
    """
    plugins: dict[str, type[BaseAdapter]] = {}

    if not plugin_dir.exists() or not plugin_dir.is_dir():
        return plugins

    import sys
    # Add directory to path temporarily
    str_dir = str(plugin_dir)
    if str_dir not in sys.path:
        sys.path.insert(0, str_dir)

    try:
        for py_file in plugin_dir.glob("*.py"):
            if py_file.name.startswith("_"):
                continue

            module_name = py_file.stem
            try:
                spec = importlib.util.spec_from_file_location(module_name, py_file)
                if spec and spec.loader:
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)  # type: ignore[union-attr]

                    if hasattr(module, "Adapter"):
                        adapter_cls = module.Adapter
                        if (
                            hasattr(adapter_cls, "platform_name")
                            and adapter_cls.platform_name
                        ):
                            plugins[adapter_cls.platform_name] = adapter_cls
            except Exception:
                continue
    finally:
        if str_dir in sys.path:
            sys.path.remove(str_dir)

    return plugins


def discover_all_plugins(
    extra_dirs: Optional[list[Path]] = None,
) -> dict[str, type[BaseAdapter]]:
    """Discover all plugins from all sources.

    Args:
        extra_dirs: Optional additional directories to scan.

    Returns:
        Dict of platform_name -> adapter class.
    """
    plugins: dict[str, type[BaseAdapter]] = {}

    # Entry points (external packages)
    plugins.update(discover_entry_point_plugins())

    # Extra directories
    if extra_dirs:
        for d in extra_dirs:
            plugins.update(discover_directory_plugins(d))

    return plugins
