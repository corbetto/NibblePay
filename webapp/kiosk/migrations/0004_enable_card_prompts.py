from django.db import migrations


def enable_prompts(apps, schema_editor):
    """Turn the identification prompts on for this deployment

    Done as a data migration so an existing kiosk gets the prompts on deploy
    without someone having to visit the admin, and so a fresh install starts
    with them on too. Staff can turn either off again in Kiosk Settings.
    """
    KioskSettings = apps.get_model('kiosk', 'KioskSettings')
    settings_row, _ = KioskSettings.objects.get_or_create(pk=1)
    settings_row.prompt_new_cards = True
    settings_row.prompt_missing_alias = True
    settings_row.save()


def disable_prompts(apps, schema_editor):
    KioskSettings = apps.get_model('kiosk', 'KioskSettings')
    settings_row = KioskSettings.objects.filter(pk=1).first()
    if settings_row:
        settings_row.prompt_new_cards = False
        settings_row.prompt_missing_alias = False
        settings_row.save()


class Migration(migrations.Migration):

    dependencies = [
        ('kiosk', '0003_kiosksettings_prompt_missing_alias'),
    ]

    operations = [
        migrations.RunPython(enable_prompts, disable_prompts),
    ]
