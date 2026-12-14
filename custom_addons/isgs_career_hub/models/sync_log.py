from odoo import fields, models


class IsgsSyncLog(models.Model):
    _name = 'isgs.sync.log'
    _description = 'Journal de synchronisation des opportunités'
    _order = 'date desc'
    _rec_name = 'date'

    date = fields.Datetime(string='Date', default=fields.Datetime.now, required=True)
    trigger = fields.Selection(
        [('button', 'Bouton'), ('cron', 'Tâche planifiée')],
        string='Déclencheur', default='button')
    user_id = fields.Many2one('res.users', string='Lancé par',
                              default=lambda self: self.env.user)
    state = fields.Selection(
        [('running', 'En cours'), ('done', 'Terminé'), ('error', 'Erreur')],
        string='État', default='running')
    received_count = fields.Integer(string='Offres reçues')
    kept_count = fields.Integer(string='Offres retenues')
    error_message = fields.Text(string="Message d'erreur")