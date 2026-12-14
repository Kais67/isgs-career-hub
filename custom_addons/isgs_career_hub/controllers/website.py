from odoo import http
from odoo.http import request


class IsgsOpportunityWebsite(http.Controller):

    @http.route('/opportunities', type='http', auth='public', website=True)
    def opportunity_list(self, category=None, **kwargs):
        Opportunity = request.env['isgs.opportunity'].sudo()
        categories = Opportunity._fields['category'].selection
        domain = [('is_published', '=', True)]
        if category in [key for key, label in categories]:
            domain.append(('category', '=', category))
        else:
            category = None
        return request.render('isgs_career_hub.opportunity_list_page', {
            'opportunities': Opportunity.search(domain),
            'categories': categories,
            'current_category': category,
        })

    @http.route('/opportunities/<int:opportunity_id>', type='http', auth='public', website=True)
    def opportunity_detail(self, opportunity_id, **kwargs):
        opportunity = request.env['isgs.opportunity'].sudo().browse(opportunity_id)
        if not opportunity.exists() or not opportunity.is_published:
            raise request.not_found()
        return request.render('isgs_career_hub.opportunity_detail_page', {
            'opportunity': opportunity,
        })