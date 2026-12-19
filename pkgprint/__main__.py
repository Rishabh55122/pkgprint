"""Allow ``python -m pkgprint`` as an alias for the ``pkgprint`` CLI."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
