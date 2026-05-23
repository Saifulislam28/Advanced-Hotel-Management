from odoo import models,fields,api

class HotelRoom(models.Model):
    _inherit = 'product.template'
    
    is_hotel_room = fields.Boolean(string="Is a Hotel Room",default=False)
    room_type = fields.Selection([
        
        ('deluxe','Deluxe'),
        ('suite','Suite'),
        ('standard','Standard'),
    ], string="Room Type")
    
    floor = fields.Char(string="Floor/Level")
    state = fields.Selection([
        
        ('available','Available'),
        ('occupied','Occupied'),
        ('dirty','Dirty'),
        ('maintenance','Maintenance'),
    ],default='available',string="Room Status")
    
    kanban_color = fields.Integer(compute="_compute_kanban_color")
    
    def _compute_kanban_color(self):
        for record in self:
            if record.state == 'available':
                record.kanban_color = 10  
            elif record.state == 'occupied':
                record.kanban_color = 1  
            elif record.state == 'dirty':
                record.kanban_color = 3   
            elif record.state == 'maintenance':
                record.kanban_color = 4  
            else:
                record.kanban_color = 0