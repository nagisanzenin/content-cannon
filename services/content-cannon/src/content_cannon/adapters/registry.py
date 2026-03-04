"""Adapter registry: discover, register, and lookup platform adapters."""

import importlib
import pkgutil
from importlib.metadata import entry_points
from typing import Optional

from content_cannon.adapters.base import BaseAdapter


class AdapterRegistry:
    """Registry for platform adapters.

    Discovers built-in adapters via directory scanning and external plugins
    via entry_points.
    """

    _adapters: dict[str, type[BaseAdapter]] = {}
    _discovered: bool = False

    @classmethod
    def discover_builtin(cls) -> None:
        """Scan adapters/api/ and adapters/browser/ directories."""
        for subpackage in ["api", "browser"]:
            try:
                package = importlib.import_module(
                    f"content_cannon.adapters.{subpackage}"
                )
            except ImportError:
                continue

            if not hasattr(package, "__path__"):
                continue

            for _, module_name, _ in pkgutil.iter_modules(package.__path__):
                try:
                    module = importlib.import_module(
                        f"content_cannon.adapters.{subpackage}.{module_name}"
                    )
                    if hasattr(module, "Adapter"):
                        adapter_cls = module.Adapter
                        if (
                            hasattr(adapter_cls, "platform_name")
                            and adapter_cls.platform_name
                        ):
                            cls._adapters[adapter_cls.platform_name] = adapter_cls
                except Exception:
                    # Skip adapters that fail to import
                    continue

    @classmethod
    def discover_plugins(cls) -> None:
        """Discover external plugins via entry_points."""
        try:
            eps = entry_points(group="content_cannon.adapters")
            for ep in eps:
                try:
                    adapter_cls = ep.load()
                    if (
                        hasattr(adapter_cls, "platform_name")
                        and adapter_cls.platform_name
                    ):
                        cls._adapters[adapter_cls.platform_name] = adapter_cls
                except Exception:
                    continue
        except Exception:
            pass

    @classmethod
    def discover_all(cls) -> None:
        """Run full adapter discovery (built-in + plugins)."""
        if cls._discovered:
            return
        cls.discover_builtin()
        cls.discover_plugins()
        cls._discovered = True

    @classmethod
    def register(cls, adapter_cls: type[BaseAdapter]) -> None:
        """Manually register an adapter class.

        Args:
            adapter_cls: The adapter class to register.
        """
        cls._adapters[adapter_cls.platform_name] = adapter_cls

    @classmethod
    def get(cls, platform_name: str) -> type[BaseAdapter]:
        """Get an adapter class by platform name.

        Args:
            platform_name: The platform identifier.

        Returns:
            The adapter class.

        Raises:
            KeyError: If no adapter is registered for the platform.
        """
        cls.discover_all()
        if platform_name not in cls._adapters:
            raise KeyError(
                f"No adapter registered for platform '{platform_name}'. "
                f"Available: {', '.join(cls._adapters.keys())}"
            )
        return cls._adapters[platform_name]

    @classmethod
    def all(cls) -> dict[str, type[BaseAdapter]]:
        """Get all registered adapters.

        Returns:
            Dict of platform_name -> adapter class.
        """
        cls.discover_all()
        return dict(cls._adapters)

    @classmethod
    def get_or_none(cls, platform_name: str) -> Optional[type[BaseAdapter]]:
        """Get an adapter class, returning None if not found.

        Args:
            platform_name: The platform identifier.

        Returns:
            The adapter class, or None.
        """
        cls.discover_all()
        return cls._adapters.get(platform_name)

    @classmethod
    def reset(cls) -> None:
        """Clear the registry (mainly for testing)."""
        cls._adapters.clear()
        cls._discovered = False
