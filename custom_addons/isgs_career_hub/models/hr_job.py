from odoo import fields, models


class HrJob(models.Model):
    _inherit = 'hr.job'

    required_skill_ids = fields.Many2many('isgs.skill', string='Compétences requises')
    internship_type = fields.Selection([
        ('pfe', 'Stage PFE'),
        ('summer', "Stage d'été"),
        ('initiation', "Stage d'initiation"),
    ], string='Type de stage')
    partner_company_id = fields.Many2one(
        'res.partner', string='Entreprise partenaire', domain=[('is_company', '=', True)])
    remuneration = fields.Char(string='Rémunération')