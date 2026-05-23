
from odoo import fields,models,api
from odoo.exceptions import ValidationError

class PosOrder(models.Model):
    _inherit = 'pos.order'
    
    hotel_booking_id = fields.Many2one('sale.order',string="Hotel Booking")
    
    def action_pos_order_paid(self):
        res = super(PosOrder,self).action_pos_order_paid()
        for order in self:
            if order.hotel_booking_id:
                for line in order.lines:
                    self.env['sale.order.line'].create({
                        
                        'order_id':order.hotel_booking_id.id,
                        'product_id':line.product_id.id,
                        'product_uom_qty':line.qty,
                        'price_unit':line.price_unit,
                        'name':f"Restaurant Charge: {line.product_id.name}",
                    })
        return res