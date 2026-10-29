from decimal import Decimal, InvalidOperation
from django.db import migrations


def fix_espacement_ligne(apps, schema_editor):
    conn = schema_editor.connection
    # Curseur brut pour eviter les conversions ORM et les problemes de debug SQL
    raw_cursor = conn.connection.cursor()
    raw_cursor.execute('SELECT id, espacement_ligne FROM certificats_diplometemplate')
    rows = raw_cursor.fetchall()
    updates = []
    for row_id, raw_val in rows:
        try:
            valeur = Decimal(str(raw_val)).quantize(Decimal("0.01"))
            if valeur <= 0 or valeur > Decimal("9.99"):
                raise ValueError()
        except (InvalidOperation, ValueError, TypeError):
            valeur = Decimal("1.50")
            updates.append((str(valeur), row_id))
    if updates:
        raw_cursor.executemany(
            'UPDATE certificats_diplometemplate SET espacement_ligne = ? WHERE id = ?',
            updates,
        )
        conn.connection.commit()


class Migration(migrations.Migration):

    dependencies = [
        ("certificats", "0008_champs_certificat"),
    ]

    operations = [
        migrations.RunPython(fix_espacement_ligne, migrations.RunPython.noop),
    ]
