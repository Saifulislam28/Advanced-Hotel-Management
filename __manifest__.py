{
    'name': 'Advanced Hotel Management',
    'version': '13.0.1.0.0',
    'category': 'Hospitality',
    'summary': 'Manage Hotel Rooms, Bookings and Guests via Odoo Inheritance',
    'depends': ['base', 'sale', 'mail', 'project', 'point_of_sale'],
    'data': [
        'security/ir.model.access.csv',
        'views/hotel_room_views.xml',
        'views/hotel_guest_views.xml',
        'views/hotel_booking_views.xml',
        'views/hotel_reports.xml',
        'views/hotel_pos_views.xml',
        'views/hotel_season_views.xml',
        'views/wizard_view.xml',
        'data/night_audit_cron.xml',
        'data/mail_template_data.xml', 
        'views/hotel_menus.xml',
        
    ],
    'installable': True,
    'application': True,
}