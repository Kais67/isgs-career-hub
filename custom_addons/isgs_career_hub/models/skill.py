from odoo import fields, models


class IsgsSkill(models.Model):
    _name = 'isgs.skill'
    _description = 'Compétence'
    _order = 'category, name'

    name = fields.Char(string='Compétence', required=True)
    category = fields.Selection([
        ('language', 'Langage de programmation'),
        ('data', 'Data et BI'),
        ('ai', 'IA et Machine Learning'),
        ('database', 'Bases de données'),
        ('tool', 'Outils'),
        ('soft', 'Savoir-être'),
    ], string='Catégorie', required=True, default='tool')
    active = fields.Boolean(default=True)

    _name_uniq = models.Constraint('UNIQUE(name)', "Cette compétence existe déjà.")