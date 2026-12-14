from odoo import fields, models


class IsgsOpportunity(models.Model):
    _name = 'isgs.opportunity'
    _description = 'Opportunité de stage externe'
    _order = 'relevance_score desc, id desc'

    name = fields.Char(string='Titre', required=True)
    external_id = fields.Char(string='Identifiant externe', required=True, index=True)
    source = fields.Selection(
        [('aiesec', 'AIESEC'), ('remotive', 'Remotive')],
        string='Source', required=True, default='aiesec')
    url = fields.Char(string='Lien de candidature')
    company = fields.Char(string='Entreprise')
    country = fields.Char(string='Pays')
    location = fields.Char(string='Ville')
    salary = fields.Char(string='Salaire')
    duration = fields.Selection(
        [('short', 'Courte'), ('medium', 'Moyenne'), ('long', 'Longue')],
        string='Durée')
    description = fields.Html(string='Description')
    category = fields.Selection([
        ('data_science', 'Data Science'),
        ('data_analysis', 'Data Analysis'),
        ('data_engineering', 'Data Engineering'),
        ('ai_ml', 'IA et Machine Learning'),
        ('database', 'Bases de données'),
        ('backend_data', 'Backend orienté données'),
        ('other', 'Autre'),
    ], string='Catégorie')
    relevance_score = fields.Integer(string='Score de pertinence')
    summary_fr = fields.Text(string='Résumé (FR)')
    gemini_reason = fields.Text(string='Justification de Gemini')
    is_published = fields.Boolean(string='Publiée sur le site', default=False)
    active = fields.Boolean(default=True)
    last_sync = fields.Datetime(string='Dernière synchronisation')

    _external_id_uniq = models.Constraint(
        'UNIQUE(external_id)',
        "Cette offre existe déjà (même identifiant externe).",
    )