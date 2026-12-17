from odoo import fields, http
from odoo.http import request


class IsgsOpportunityApi(http.Controller):

    def _check_token(self):
        token = request.env['ir.config_parameter'].sudo().get_param('isgs.api_token')
        header = request.httprequest.headers.get('Authorization', '')
        return bool(token) and header == f'Bearer {token}'

    @http.route('/isgs/api/opportunities', type='http', auth='public',
                methods=['POST'], csrf=False)
    def ingest_opportunity(self, **kwargs):
        # 1. Vérifier le jeton (sinon : refus 401)
        if not self._check_token():
            return request.make_json_response({'error': 'unauthorized'}, status=401)

        # 2. Lire le JSON envoyé par n8n
        data = request.get_json_data() or {}
        if not data.get('external_id') or not data.get('title'):
            return request.make_json_response(
                {'error': 'external_id et title sont obligatoires'}, status=400)

        Opportunity = request.env['isgs.opportunity'].sudo().with_context(active_test=False)
        categories = [key for key, _label in Opportunity._fields['category'].selection]
        duration = data.get('duration')
        category = data.get('category')

        vals = {
            'external_id': data['external_id'],
            'name': data['title'],
            'source': data.get('source') if data.get('source') in ('aiesec', 'remotive') else 'aiesec',
            'url': data.get('url'),
            'company': data.get('company'),
            'country': data.get('country'),
            'location': data.get('location'),
            'salary': data.get('salary'),
            'duration': duration if duration in ('short', 'medium', 'long') else False,
            'description': data.get('description'),
            'category': category if category in categories else 'other',
            'relevance_score': int(data.get('relevance_score') or 0),
            'summary_fr': data.get('summary_fr'),
            'gemini_reason': data.get('gemini_reason'),
            'last_sync': fields.Datetime.now(),
        }

        # 3. Créer l'offre, ou la mettre à jour si elle existe déjà
        record = Opportunity.search([('external_id', '=', vals['external_id'])], limit=1)
        if record:
            record.write(vals)
            status = 'updated'
        else:
            vals['is_published'] = vals['relevance_score'] >= 80
            record = Opportunity.create(vals)
            status = 'created'

        return request.make_json_response({'status': status, 'id': record.id})
    
    @http.route('/isgs/api/sync_log', type='http', auth='public',
                methods=['POST'], csrf=False)
    def update_sync_log(self, **kwargs):
        if not self._check_token():
            return request.make_json_response(
                {'error': 'unauthorized'}, status=401)

        data = request.get_json_data() or {}

        try:
            sync_log_id = int(data.get('sync_log_id') or 0)
        except (TypeError, ValueError):
            sync_log_id = 0

        log = request.env['isgs.sync.log'].sudo().browse(sync_log_id)

        if not sync_log_id or not log.exists():
            return request.make_json_response(
                {'error': 'sync log not found'}, status=404)

        state = data.get('state')
        if state not in ('running', 'done', 'error'):
            return request.make_json_response(
                {'error': 'invalid state'}, status=400)

        try:
            received_count = max(0, int(data.get('received_count') or 0))
            kept_count = max(0, int(data.get('kept_count') or 0))
        except (TypeError, ValueError):
            return request.make_json_response(
                {'error': 'invalid counts'}, status=400)

        log.write({
            'state': state,
            'received_count': received_count,
            'kept_count': kept_count,
            'error_message': data.get('error_message') or False,
        })

        return request.make_json_response({
            'status': 'updated',
            'sync_log_id': log.id
        })


    @http.route('/isgs/api/applicant_analysis', type='http', auth='public',
                methods=['POST'], csrf=False)
    def receive_applicant_analysis(self, **kwargs):
        # 1. Vérifier le jeton (sinon : refus 401)
        if not self._check_token():
            return request.make_json_response({'error': 'unauthorized'}, status=401)

        # 2. Lire le JSON envoyé par n8n (WF2) et retrouver la candidature
        data = request.get_json_data() or {}
        try:
            applicant_id = int(data.get('applicant_id') or 0)
        except (TypeError, ValueError):
            applicant_id = 0
        applicant = request.env['hr.applicant'].sudo().browse(applicant_id)
        if not applicant_id or not applicant.exists():
            return request.make_json_response({'error': 'applicant not found'}, status=404)

        # 3. Garder seulement les compétences qui existent dans notre liste
        Skill = request.env['isgs.skill'].sudo()
        found = Skill.search([('name', 'in', data.get('skills_found') or [])])
        missing = Skill.search([('name', 'in', data.get('skills_missing') or [])])
        try:
            score = max(0, min(100, int(data.get('score') or 0)))
        except (TypeError, ValueError):
            score = 0

        # 4. Écrire le résultat dans l'onglet Analyse IA
        applicant.write({
            'ai_status': 'done',
            'ai_score': score,
            'ai_summary': data.get('summary') or '',
            'ai_reason': data.get('reason') or '',
            'ai_skill_ids': [fields.Command.set(found.ids)],
            'ai_missing_skill_ids': [fields.Command.set(missing.ids)],
            'ai_analysis_date': fields.Datetime.now(),
            'ai_error': False,
        })
        applicant._isgs_route_by_score()
        return request.make_json_response({'status': 'ok', 'id': applicant.id})