from django.db import migrations


def seed_sectores(apps, schema_editor):
    SectorEmpresarial = apps.get_model('sectors', 'SectorEmpresarial')
    sectores = [
        {
            'slug': 'tecnologia',
            'numero': '01',
            'titulo': 'Tecnología',
            'resumen': 'Software, automatización y soluciones digitales.',
            'descripcion': (
                'Diseño y desarrollo de plataformas web, sistemas empresariales, '
                'automatización de procesos e integración de servicios digitales a medida.'
            ),
            'capacidades': [
                'Desarrollo de sistemas web y plataformas corporativas',
                'Integración de APIs y automatización operativa',
                'Infraestructura cloud y continuidad tecnológica',
            ],
            'activo': True,
        },
        {
            'slug': 'arquitectura-ingenieria',
            'numero': '02',
            'titulo': 'Arquitectura e Ingeniería',
            'resumen': 'Diseño, ingeniería y ejecución de proyectos reales.',
            'descripcion': (
                'Planificación arquitectónica, ingeniería estructural y gestión integral '
                'de proyectos constructivos pensados para las personas y la eficiencia operativa.'
            ),
            'capacidades': [
                'Diseño arquitectónico y modelado de espacios',
                'Supervisión e ingeniería de proyectos',
                'Control técnico y seguimiento de obra',
            ],
            'activo': True,
        },
        {
            'slug': 'gestion-empresarial',
            'numero': '03',
            'titulo': 'Gestión Empresarial',
            'resumen': 'Estrategia, procesos, productos y soluciones organizacionales.',
            'descripcion': (
                'Acompañamiento estratégico, optimización operativa y comercialización '
                'de productos y soluciones orientadas a resultados medibles.'
            ),
            'capacidades': [
                'Estandarización de procesos y control de recursos',
                'Provisión de productos y soluciones corporativas',
                'Capacitación y fortalecimiento de equipos',
            ],
            'activo': True,
        },
    ]
    for data in sectores:
        SectorEmpresarial.objects.get_or_create(slug=data['slug'], defaults=data)


def unseed_sectores(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('sectors', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_sectores, unseed_sectores),
    ]
