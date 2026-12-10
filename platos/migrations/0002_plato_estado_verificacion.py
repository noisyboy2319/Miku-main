from django.db import migrations, models


class Migration(migrations.Migration):
    """Agrega la verificación de platos.

    Los platos que ya existían se conservan como APROBADO para que el catálogo
    no quede vacío al actualizar; los platos nuevos nacen PENDIENTE.
    """

    dependencies = [
        ("platos", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="plato",
            name="estado",
            field=models.CharField(
                choices=[("PENDIENTE", "En revisión"), ("APROBADO", "Aprobado"), ("RECHAZADO", "Rechazado")],
                default="APROBADO",
                help_text="Solo el ADMIN aprueba o rechaza. Un plato nuevo o modificado queda en revisión.",
                max_length=10,
                verbose_name="estado de verificación",
            ),
        ),
        migrations.AlterField(
            model_name="plato",
            name="estado",
            field=models.CharField(
                choices=[("PENDIENTE", "En revisión"), ("APROBADO", "Aprobado"), ("RECHAZADO", "Rechazado")],
                default="PENDIENTE",
                help_text="Solo el ADMIN aprueba o rechaza. Un plato nuevo o modificado queda en revisión.",
                max_length=10,
                verbose_name="estado de verificación",
            ),
        ),
        migrations.AddField(
            model_name="plato",
            name="motivo_rechazo",
            field=models.TextField(blank=True, default="", verbose_name="motivo del rechazo"),
        ),
    ]
