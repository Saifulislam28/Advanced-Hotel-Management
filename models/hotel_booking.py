from odoo import models,fields,api,_
from odoo.exceptions import ValidationError
from datetime import datetime, time,date
import pytz 

class HotelBooking(models.Model):
    _inherit = 'sale.order'
    
    checkin_date = fields.Datetime(string="Check-in Date",default=fields.Datetime.now)
    checkout_date =  fields.Datetime(string="Check-out Date")
    duration_nights = fields.Integer(string="Duration (Nights)",compute="_compute_duration",store=True)
    state = fields.Selection(selection_add=[('overdue', 'Overdue')])
    room_type = fields.Selection(related='order_line.product_id.room_type', string="Room Type", readonly=True, store=True)
    
    def action_confirm(self):
        res = super(HotelBooking,self).action_confirm()
        
        template_id = self.env.ref('hotel_management_system.email_template_hotel_booking_confirm', raise_if_not_found=False)
        
        for order in self:
            for line in order.order_line:
                if line.product_id.is_hotel_room:
                    line.product_id.state = 'occupied'
            
            if template_id and order.partner_id.email:
                template_id.send_mail(order.id, force_send=True)
                
                order.message_post(body=_("Confirmation Email successfully sent to guest at %s") % order.partner_id.email)
            elif not order.partner_id.email:
                order.message_post(body=_("Warning: Could not send confirmation email because the guest has no email address set."))
                
        return res
    
    def action_cancel(self):
        res = super(HotelBooking,self).action_cancel()
        for order in self:
            for line in order.order_line:
                if line.product_id.is_hotel_room:
                    line.product_id.state = 'available'
        return res
    
    @api.constrains('checkin_date','checkout_date','duration_nights')
    def _check_room_availability(self):
        for order in self:
            for line in order.order_line:
                if line.product_id.is_hotel_room:
                    overlapping_bookings = self.env['sale.order.line'].search([
                        
                        ('product_id', '=',line.product_id.id),
                        ('order_id.state', 'in',['sale','done']),
                        ('order_id', '!=', order.id),
                        ('order_id.checkin_date', '<', order.checkout_date),
                        ('order_id.checkout_date', '>', order.checkin_date)
                    ])
                    if overlapping_bookings:
                        raise ValidationError(f"Room {line.product_id.name} is already booked for these dates!")
    
    @api.depends('checkin_date','checkout_date')
    def _compute_duration(self):
        for rec in self:
            if rec.checkin_date and rec.checkout_date:
                if rec.checkin_date > rec.checkout_date:
                    raise ValidationError("Check-out date cannot be before Check-in date!")
                delta = rec.checkout_date - rec.checkin_date
                rec.duration_nights = delta.days if delta.days > 0 else 1
                
            else:
                rec.duration_nights = 0
                
    @api.onchange('duration_nights','order_line')
    def _onchange_duration_update_price(self):
        for line in self.order_line:
            if line.product_id.is_hotel_room:
                line.price_unit = line.product_id.list_price * self.duration_nights
                
    
    
    def action_checkout(self):
        for rec in self:
            for line in rec.order_line:
                line.product_id.state = 'dirty'
                
                self.env['project.task'].create({
                    
                    'name':f'Maintenance & Cleaning: {line.product_id.name}',
                    'description': f'Please clean the room after guest checkout. Order: {rec.name}',
                })
            
            if rec.state == 'sale' and not rec.invoice_ids:
                invoice = rec._create_invoices()
                invoice.action_post()
        
        return True
    
    @api.onchange('checkin_date','order_line')
    def _onchange_duration_update_price(self):
        for line in self.order_line:
            if line.product_id.is_hotel_room:
                base_price = line.product_id.list_price
                
                season = self.env['hotel.season'].search([
                    
                    ('start_date', '<=', self.checkin_date),
                    ('end_date', '>=', self.checkout_date)
                ],limit=1)
                
                multiplier = season.price_multiplier if season else 1.0
                
                line.price_unit = base_price * self.duration_nights * multiplier

    @api.onchange('checkin_date', 'checkout_date')
    def apply_extra_charges(self):
        for rec in self:
            if rec.checkin_date and rec.checkout_date:
                charge_names = ["Early Check-in Charge", "Late Check-out Charge"]
                lines_to_remove = rec.order_line.filtered(lambda l: l.name in charge_names)
                rec.order_line -= lines_to_remove
                
                user_tz = pytz.timezone(self.env.user.tz or 'UTC')
                
                checkin_dt = fields.Datetime.from_string(rec.checkin_date)
                local_checkin = pytz.utc.localize(checkin_dt).astimezone(user_tz)
                
                if local_checkin.time() < time(9,0,0):
                    self._add_extra_charge_line("Early Check-in Charge")
                
                checkout_dt = fields.Datetime.from_string(rec.checkout_date)
                local_checkout = pytz.utc.localize(checkout_dt).astimezone(user_tz)
                
                if local_checkout.time() > time(12,0,0):
                    self._add_extra_charge_line("Late Check-out Charge")
    
    def _add_extra_charge_line(self,description):
        product = self.env['product.product'].search([
            ('name', '=', 'Early/Late Charges')
        ],limit=1)
        
        if product:
            self.order_line += self.env['sale.order.line'].new({
                'order_id':self.id,
                'product_id':product.id,
                'name':description,
                'product_uom_qty':1,
                'price_unit':product.list_price,
                'product_uom': product.uom_id.id, 
                'customer_lead': 0,
            })
    
    @api.onchange('partner_id')
    def _onchange_partner_id_check_blacklist(self):
        if self.partner_id and self.partner_id.blacklisted_from_hotel:
            return {
                'warning': {
                    'title': "🛑 Guest is Blacklisted!",
                    'message': f"Warning: {self.partner_id.name} has been blacklisted.\nNotes: {self.partner_id.blacklist_notes or 'No details provided.'}",
                }
            }
       
    @api.onchange('checkin_date', 'order_line')
    def _onchange_apply_early_bird_discount(self):
        if not self.checkin_date or not self.order_line:
            return
        
        today = fields.Date.today()
        checkin_date = fields.Date.to_date(self.checkin_date)
        
        days_difference = (checkin_date - today).days
        
        print(f"DEBUG: Days Gap is {days_difference}")
        if days_difference >= 15:
            existing_discount = self.order_line.filtered(lambda l: l.name == "Early Bird Discount (10%)")
            if not existing_discount:
                current_total = sum(line.price_subtotal for line in self.order_line)
                discount_product = self.env['product.product'].search([('name', '=', 'Discount')], limit=1)
                if discount_product:
                    
                    self.order_line += self.env['sale.order.line'].new({
                        'product_id': discount_product.id,
                        'name': "Early Bird Discount (10%)",
                        'product_uom_qty': 1,
                        'price_unit': -(current_total * 0.10), # 10% Minus
                        'product_uom': discount_product.uom_id.id,
                    })
    
    def action_open_transfer_wizard(self):
        room_line = self.order_line.filtered(lambda l: l.product_id.is_hotel_room)
        old_room = room_line[0].product_id if room_line else False
        
        return {
            'name': 'Transfer Guest to Another Room',
            'type': 'ir.actions.act_window',
            'res_model': 'hotel.room.transfer.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('hotel_management_system.view_hotel_room_transfer_form').id,
            'target': 'new',
            'context': {
            'default_booking_id': self.id,
            'default_old_room_id': old_room.id if old_room else False,
            }
        }
    
    @api.model
    def _run_night_audit(self):
        today_date = date.today()
        
        overdue_bookings = self.search([
            
            ('state','=','sale'),
            ('checkout_date','<', today_date)
        ])
        
        for booking in overdue_bookings:
            booking.write({'state':'overdue'})
            
            booking.message_post(
                body=_("<b>Night Audit Alert:</b> Guest has missed the checkout deadline! Status marked as Overdue."),
                subtype_id=self.env.ref('mail.mt_note').id
            )
            
            print(f"Booking {booking.name} is now Overdue!")