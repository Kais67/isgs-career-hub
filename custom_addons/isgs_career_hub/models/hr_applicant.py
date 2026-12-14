import requests

from odoo import fields, models
from odoo.tools import html2plaintext


class HrApplicant(models.Model):
    _inherit = 'hr.applicant'

    ai_status = fields.Selection([
        ('none', 'Non analysée'),
        ('pending', 'Analyse en cours'),
        ('done', 'Analysée'),
        ('error', 'Erreur'),
    ], string='Statut IA', default='none', readonly=True, tracking=True)
    ai_score = fields.Integer(string='Score IA', readonly=True)
    ai_summary = fields.Text(string='Résumé du profil (IA)', readonly=True)
    ai_reason = fields.Text(string='Justification (IA)', readonly=True)
    ai_skill_ids = fields.Many2many(
        'isgs.skill', 'hr_applicant_isgs_skill_found_rel', 'applicant_id', 'skill_id',
        string='Compétences détectées', readonly=True)
    ai_missing_skill_ids = fields.Many2many(
        'isgs.skill', 'hr_applicant_isgs_skill_missing_rel', 'applicant_id', 'skill_id',
        string='Compétences manquantes', readonly=True)
    ai_analysis_date = fields.Datetime(string="Date d'analyse", readonly=True)
    ai_error = fields.Text(string='Erreur IA', readonly=True)

    def _isgs_notify(self, kind, title, message):
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': kind, 'title': title, 'message': message, 'sticky': False,
                'next': {'type': 'ir.actions.client', 'tag': 'soft_reload'},
            },
        }

    def _isgs_find_cv(self):
        """Retourne le dernier PDF joint à la candidature (ou à la fiche candidat)."""
        self.ensure_one()
        Attachment = self.env['ir.attachment'].sudo()
        files = Attachment.search([
            ('res_model', '=', 'hr.applicant'),
            ('res_id', '=', self.id),
        ], order='id desc')
        if not files and 'candidate_id' in self._fields and self.candidate_id:
            files = Attachment.search([
                ('res_model', '=', 'hr.candidate'),
                ('res_id', '=', self.candidate_id.id),
            ], order='id desc')
        return files.filtered(
            lambda f: 'pdf' in (f.mimetype or '') or (f.name or '').lower().endswith('.pdf'))[:1]




    def _isgs_route_by_score(self):
        """Place la candidature dans la colonne qui correspond à son score IA."""
        for applicant in self:
            # On ne touche pas aux candidatures déjà en entretien ou plus loin
            if applicant.stage_id and applicant.stage_id.sequence > 1:
                continue
            if applicant.ai_score >= 75:
                xmlid = 'isgs_career_hub.stage_ai_shortlist'
            elif applicant.ai_score >= 50:
                xmlid = 'isgs_career_hub.stage_ai_review'
            else:
                xmlid = 'isgs_career_hub.stage_ai_low'
            stage = self.env.ref(xmlid, raise_if_not_found=False)
            if stage:
                applicant.stage_id = stage
    def action_ai_analyze(self):
        params = self.env['ir.config_parameter'].sudo()
        url = params.get_param('isgs.n8n_webhook_cv')
        secret = params.get_param('isgs.n8n_secret')
        all_skills = self.env['isgs.skill'].sudo().search([]).mapped('name')
        errors = []
        for applicant in self:
            cv = applicant._isgs_find_cv()
            if not cv:
                applicant.write({'ai_status': 'error', 'ai_error': "Aucun CV PDF joint à la candidature."})
                errors.append(applicant.display_name)
                continue
            job = applicant.job_id
            payload = {
                'applicant_id': applicant.id,
                'candidate_name': getattr(applicant, 'partner_name', False) or applicant.display_name,
                'job_name': job.name or '',
                'job_description': html2plaintext(job.description or ''),
                'required_skills': job.required_skill_ids.mapped('name'),
                'known_skills': all_skills,
                'cv_filename': cv.name,
                'cv_base64': cv.datas.decode(),
            }
            try:
                response = requests.post(url, json=payload, headers={'X-ISGS-Secret': secret}, timeout=15)
                response.raise_for_status()
            except requests.RequestException as error:
                applicant.write({'ai_status': 'error', 'ai_error': str(error)})
                errors.append(applicant.display_name)
                continue
            applicant.write({'ai_status': 'pending', 'ai_error': False})
        if errors:
            return self._isgs_notify('danger', "Échec de l'analyse IA", "Voir l'onglet Analyse IA : " + ', '.join(errors))
        return self._isgs_notify('success', 'Analyse IA lancée', 'Le résultat arrivera dans quelques secondes.')