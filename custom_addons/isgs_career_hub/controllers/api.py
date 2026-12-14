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