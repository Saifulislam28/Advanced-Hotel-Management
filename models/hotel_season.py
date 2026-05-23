from odoo import models,fields,api

class HotelSeason(models.Model):
    _name = 'hotel.season'
    _description = 'Hotel Season Rates'
    
    name = fields.Char(string="Season Name",required=True)
    start_date = fields.Date(string="Start Date",required=True)
    end_date = fields.Date(string="End Date",required=True)
    price_multiplier = fields.Float(string="Price Multiplier", default=1.0, help="1.2 means 20% increase")