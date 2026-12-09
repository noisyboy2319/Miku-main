from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("restaurantes", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="establecimiento",
            name="fotografia",
            field=models.ImageField(
                blank=True,
                help_text="Imagen JPG o PNG de hasta 5 MB.",
                null=True,
                upload_to="restaurantes/",
                verbose_name="fotografía del establecimiento",
            ),
        ),
    ]
