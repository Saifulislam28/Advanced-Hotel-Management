from odoo import models,fields,api

class HotelGuest(models.Model):
    _inherit = 'res.partner'
    
    is_guest = fields.Boolean(string="Is Guest",default=False)
    gender = fields.Selection([
        
        ('male','Male'),
        ('female','Female'),
        ('prefer not to say','Prefer Not To Say'),
    ],string="Gender")
    
    id_card_type = fields.Selection([
        ('cnic', 'CNIC'),
        ('passport', 'Passport'),
        ('license', 'Driving License'),
    ],string="ID Card Type", default='cnic')
    
    id_card_number = fields.Char(string="ID Card Number")
    
    booking_count = fields.Integer(compute="_compute_booking_count")
    
    blacklisted_from_hotel = fields.Boolean(string="Blacklisted from Hotel", default=False)
    blacklist_notes = fields.Text(string="Reason for Blacklist")    
    
    def _compute_booking_count(self):
        for rec in self:
            rec.booking_count = self.env['sale.order'].search_count([('partner_id','=',rec.id)])
    
    def action_view_bookings(self):
        self.ensure_one()
        return {
            
            'name':'Guest Booking',
            'res_model':'sale.order',
            'view_mode':'tree,form',
            'domain':[('partner_id', '=',self.id)],
            'type':'ir.actions.act_window',
            'context': dict(self._context, default_partner_id=self.id), 
            'target': 'current', 
        }
    
