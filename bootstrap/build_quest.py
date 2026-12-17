"""Quest build entry point.

Re-exports the shared Android build stages from :mod:`bootstrap.build_android`
so that :mod:`quest_prep.prep_pipeline` (running on the headset) can call
``build_quest.run_build(...)`` and ``build_quest.patched_libue4(...)``.
"""
from bootstrap.build_android import patched_libue4, run_build  # noqa: F401

__all__ = ["run_build", "patched_libue4"]
