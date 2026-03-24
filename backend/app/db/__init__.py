"""Database package.

Import :class:`~app.db.base.Base` for models. Use :mod:`app.db.session` for
``engine``, ``SessionLocal``, :func:`~app.db.session.get_db`, and
:func:`~app.db.session.session_scope`. Engine construction lives in
:mod:`app.db.database`.
"""

from app.db.base import Base

__all__ = ["Base"]
