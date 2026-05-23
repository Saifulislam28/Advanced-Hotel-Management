from odoo import models,fields,api,_

class HotelRoomTransferWizard(models.TransientModel):
    _name = 'hotel.room.transfer.wizard'
    _description = 'Room Transfer Wizard'
    
    booking_id = fields.Many2one('sale.order', string="Current Booking",readonly=True)
    old_room_id = fields.Many2one('product.product', string="Old Room",readonly=True)
    
    new_room_id = fields.Many2one('product.product', string="New Room", required=True, domain=[('state', '=', 'available')])
    
    
    def action_transfer(self):
        # 1. Room States update karein (Template level par)
        # Kyunke product.product template se linked hota hai, status update ho jayega
        if self.old_room_id:
            self.old_room_id.product_tmpl_id.state = 'dirty'
        
        if self.new_room_id:
            self.new_room_id.product_tmpl_id.state = 'occupied'
        
        # 2. Sales Order Line update karein
        for line in self.booking_id.order_line:
            # Ab ye comparison sahi chale ga (Dono product.product hain)
            if line.product_id.id == self.old_room_id.id:
                line.write({
                    'product_id': self.new_room_id.id,
                    'name': f"Room Transfer: {self.new_room_id.display_name}",
                    'price_unit': self.new_room_id.list_price,
                    'product_uom_qty': 1.0,
                })
                break
        
        # 3. History maintain karein
        self.booking_id.message_post(body=_(f"Room Transferred from {self.old_room_id.name} to {self.new_room_id.name}."))
        
        # 4. Page Reload signal bhejien taake UI foran update ho
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }