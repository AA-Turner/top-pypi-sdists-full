from django.core.management.base import BaseCommand
from django.db import models, connection
from django.db.migrations.recorder import MigrationRecorder
from django.apps import apps


def check_integrity(apps, connection, style) -> list[str]:
    EveCharacter = apps.get_model('eveonline', 'EveCharacter')
    EveCorporationInfo = apps.get_model('eveonline', 'EveCorporationInfo')
    EveAllianceInfo = apps.get_model('eveonline', 'EveAllianceInfo')
    EveFactionInfo = apps.get_model('eveonline', 'EveFactionInfo')

    print(style.MIGRATE_LABEL("Checking database integrity before migrating eveonline model primary keys:"))

    errors = []

    # since we're going to alter primary keys one-by-one, it's possible we'll end up colliding with an existing primary key which is in the ID range: https://developers.eveonline.com/docs/guides/id-ranges/
    # filter out any models where their primary key matches the character_id as this indicates we're resuming a partial migration and is not problematic
    print("  Checking EveCharacter models for ID collisions... ", end="", flush=True)
    if EveCharacter.objects.exclude(id=models.F('character_id')).filter(id__gte=90000000).exists():
        print(style.ERROR("Error"))
        errors.append("EveCharacter with primary key in character ID range, cannot safely migrate.")
    else:
        print(style.SUCCESS("OK"))
    print("  Checking EveCorporationInfo models for ID collisions... ", end="", flush=True)
    if EveCorporationInfo.objects.exclude(id=models.F('corporation_id')).filter(id__gte=90000000).exists():
        print(style.ERROR("Error"))
        errors.append("EveCorporationInfo with primary key in corporation ID range, cannot safely migrate.")
    else:
        print(style.SUCCESS("OK"))
    print("  Checking EveAllianceInfo models for ID collisions... ", end="", flush=True)
    if EveAllianceInfo.objects.exclude(id=models.F('alliance_id')).filter(id__gte=90000000).exists():
        print(style.ERROR("Error"))
        errors.append("EveAllianceInfo with primary key in alliance ID range, cannot safely migrate.")
    else:
        print(style.SUCCESS("OK"))
    print("  Checking EveFactionInfo models for ID collisions... ", end="", flush=True)
    if EveFactionInfo.objects.exclude(id=models.F('faction_id')).filter(id__gte=500000).exists():
        print(style.ERROR("Error"))
        errors.append("EveFactionInfo with primary key in faction ID range, cannot safely migrate.")
    else:
        print(style.SUCCESS("OK"))

    # models in apps not in settings.INSTALLED_APPS cannot be checked for foreign keys - improperly uninstalled apps could leave dangling constraints
    # check all applied migrations against the app registry to verify there's no risk
    print("  Checking applied migrations... ", end="", flush=True)
    recorder = MigrationRecorder(connection)
    recorded_migrations = recorder.applied_migrations()
    installed_apps = apps.app_configs.keys()
    appnames = [name for name, migration in recorded_migrations.keys()]
    notinstalled = []
    for name in appnames:
        if name not in installed_apps and name not in notinstalled:
            notinstalled.append(name)
    if notinstalled:
        print(style.ERROR("Error"))
        errors.append(
            "Migrations exist in the database for apps which are not currently installed:"
            f"\n\t{', '.join(notinstalled)}"
            "\nReinstall these apps and follow the proper uninstall process before migrating primary keys."
            "\nhttps://allianceauth.readthedocs.io/en/latest/maintenance/apps.html#removing-apps"
        )
    else:
        print(style.SUCCESS("OK"))

    return errors


class Command(BaseCommand):
    help = 'Check database integrity before migrating eveonline model primary keys.'

    def handle(self, *args, **options) -> None:
        errors = check_integrity(apps, connection, style=self.style)
        if errors:
            print(self.style.ERROR("\n \n".join(errors)))
        else:
            print(self.style.SUCCESS("Safe to proceed with migration. ") + self.style.MIGRATE_LABEL("Back up your database first."))
