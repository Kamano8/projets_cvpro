#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    default_settings = 'config.settings.production' if os.environ.get('RENDER') else 'config.settings.development'
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', default_settings)
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    # Sur Render, si migrate échoue pendant la phase de build (ex: réseau privé ou pooler pas encore connecté),
    # on affiche l'avertissement sans bloquer la création du conteneur.
    if os.environ.get('RENDER') and len(sys.argv) > 1 and sys.argv[1] == 'migrate':
        try:
            execute_from_command_line(sys.argv)
        except Exception as exc:
            sys.stderr.write(f"\n⚠️  [Render Build] Migration ignorée pendant le build : {exc}\n")
            sys.stderr.write("ℹ️  Les migrations s'effectueront au démarrage (Start Command).\n\n")
            sys.exit(0)
    else:
        execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
