{
    'name': 'ISGS Career Hub',
    'version': '19.0.1.0.0',
    'summary': 'Opportunités externes (TD11) et matching IA des candidatures',
    'author': 'Groupe G03 - ISG Sousse',
    'category': 'Human Resources/Recruitment',
    'license': 'LGPL-3',
    'depends': [
        'hr_recruitment',
        'website_hr_recruitment',
        'hr',
        'crm',
        'base_automation',
        'mail',
    ],
        'data': [
        'security/ir.model.access.csv',
        'views/opportunity_views.xml',
    ],
    'installable': True,
    'application': True,
}