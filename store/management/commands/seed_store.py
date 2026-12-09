from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from store.models import Category, Product


CATEGORIES = [
    {
        'name': 'Audio',
        'slug': 'audio',
        'description': 'Studio-grade wireless headphones and portable speakers.',
    },
    {
        'name': 'Workspace',
        'slug': 'workspace',
        'description': 'Tactile input hardware and architectural desk lighting.',
    },
    {
        'name': 'Everyday Carry',
        'slug': 'everyday-carry',
        'description': 'Durable sleeves, flasks, and travel gear.',
    },
    {
        'name': 'Home & Living',
        'slug': 'home-living',
        'description': 'Minimalist ceramics and ambient bedside hardware.',
    },
]

PRODUCTS = [
    {
        'category_slug': 'audio',
        'name': 'Studio Wireless ANC Headphones',
        'slug': 'studio-wireless-anc-headphones',
        'sku': 'NM-AUD-101',
        'short_description': '40mm dynamic drivers with hybrid active noise cancellation and 38-hour battery.',
        'description': (
            'Engineered for focused listening at your desk or in transit. Memory-foam ear cushions, '
            'multipoint Bluetooth 5.3 pairing, and low-latency USB-C audio deliver crisp detail '
            'without ear fatigue.'
        ),
        'highlights': [
            'Hybrid Active Noise Cancellation (-38 dB)',
            '38 hours playback with rapid 10-min USB-C boost',
            'Multipoint pairing across laptop and phone',
            'Foldable anodized aluminum yokes',
        ],
        'price': Decimal('189.00'),
        'compare_at_price': Decimal('229.00'),
        'stock': 18,
        'image_path': 'images/products/studio-headphones.svg',
        'badge': 'Best Seller',
        'is_featured': True,
    },
    {
        'category_slug': 'audio',
        'name': 'Acoustic Field Bluetooth Speaker',
        'slug': 'acoustic-field-bluetooth-speaker',
        'sku': 'NM-AUD-104',
        'short_description': 'Weather-sealed portable speaker with warm bass radiator and woven strap.',
        'description': (
            'Compact enough for a daypack yet tuned to fill a studio apartment. Built with an '
            'IP67 dust-and-waterproof enclosure and 16 hours of continuous runtime.'
        ),
        'highlights': [
            'Dual-driver stereo with passive bass radiator',
            'IP67 water and dust resistance',
            '16-hour rechargeable battery via USB-C',
            'Stereo pair two units wirelessly',
        ],
        'price': Decimal('89.00'),
        'compare_at_price': None,
        'stock': 14,
        'image_path': 'images/products/portable-speaker.svg',
        'badge': 'New',
        'is_featured': True,
    },
    {
        'category_slug': 'workspace',
        'name': 'Tactile 75% Mechanical Keyboard',
        'slug': 'tactile-75-mechanical-keyboard',
        'sku': 'NM-WRK-201',
        'short_description': 'Gasket-mounted aluminum chassis with hot-swappable tactile switches.',
        'description': (
            'Designed for effortless all-day typing. Features double-shot PBT keycaps, '
            'tri-mode wireless/wired connectivity, and acoustic silicone dampening layers.'
        ),
        'highlights': [
            'Hot-swappable 5-pin PCB with pre-lubed tactile switches',
            'Tri-mode: Bluetooth 5.1, 2.4GHz dongle, and USB-C',
            'Double-shot matte PBT keycaps',
            'Mac & Windows keycap modifiers included',
        ],
        'price': Decimal('139.00'),
        'compare_at_price': Decimal('165.00'),
        'stock': 9,
        'image_path': 'images/products/mechanical-keyboard.svg',
        'badge': 'Staff Pick',
        'is_featured': True,
    },
    {
        'category_slug': 'workspace',
        'name': 'Architect Halo LED Desk Lamp',
        'slug': 'architect-halo-led-desk-lamp',
        'sku': 'NM-WRK-208',
        'short_description': 'Stepless dimming and warm-to-daylight color tuning with weighted steel base.',
        'description': (
            'Precision articulated arm casts glare-free 95+ CRI illumination across your workspace. '
            'Touch rotary control adjusts brightness and color temperature from 2700K to 5000K.'
        ),
        'highlights': [
            'High-CRI 95+ flicker-free LED ring',
            'Stepless 2700K–5000K color temperature dial',
            'Counterbalanced dual-hinge arm',
            'Braided power cable with USB-C adapter',
        ],
        'price': Decimal('68.00'),
        'compare_at_price': None,
        'stock': 4,
        'image_path': 'images/products/desk-lamp.svg',
        'badge': 'Low Stock',
        'is_featured': False,
    },
    {
        'category_slug': 'everyday-carry',
        'name': 'Waxed Canvas 14" Tech Sleeve',
        'slug': 'waxed-canvas-14-tech-sleeve',
        'sku': 'NM-EDC-302',
        'short_description': 'Water-repellent organic canvas sleeve with microfiber lining and magnetic clasp.',
        'description': (
            'Protect your laptop without bulk. Constructed from 14oz dry-waxed cotton canvas with '
            'high-density foam padding and a quick-access front pocket for cables and notebooks.'
        ),
        'highlights': [
            'Fits 13" and 14" laptops snugly',
            'Plush scratch-free microfiber interior',
            'Hidden magnetic closure with brass accent',
            'Exterior zippered accessory pocket',
        ],
        'price': Decimal('44.00'),
        'compare_at_price': None,
        'stock': 25,
        'image_path': 'images/products/laptop-sleeve.svg',
        'badge': '',
        'is_featured': False,
    },
    {
        'category_slug': 'everyday-carry',
        'name': 'Matte Insulated Field Flask 750ml',
        'slug': 'matte-insulated-field-flask',
        'sku': 'NM-EDC-309',
        'short_description': 'Double-wall stainless steel bottle keeping drinks cold 24h or hot 12h.',
        'description': (
            'Finished in a grippy powder coat that resists scuffs and fits standard backpack sleeves. '
            'Leakproof wide-mouth cap makes cleaning and ice loading effortless.'
        ),
        'highlights': [
            '18/8 food-grade stainless steel, BPA-free',
            'Copper-lined vacuum insulation (24h cold / 12h hot)',
            'Leakproof terracotta loop cap',
            'Cup-holder friendly tapered base',
        ],
        'price': Decimal('34.00'),
        'compare_at_price': None,
        'stock': 32,
        'image_path': 'images/products/insulated-bottle.svg',
        'badge': '',
        'is_featured': False,
    },
    {
        'category_slug': 'home-living',
        'name': 'Pour-Over Ceramic Mug & Dripper',
        'slug': 'pour-over-ceramic-mug-dripper',
        'sku': 'NM-HOM-403',
        'short_description': 'Wheel-thrown stoneware mug paired with a matching conical coffee dripper.',
        'description': (
            'Brew a single balanced cup straight into your mug. Heat-retaining stoneware keeps '
            'temperatures steady during extraction and cleans easily in the dishwasher.'
        ),
        'highlights': [
            '350ml stoneware mug + V02-compatible dripper',
            'Spiral interior ribs for even extraction',
            'Dishwasher and microwave safe glaze',
            'Includes starter pack of 25 unbleached filters',
        ],
        'price': Decimal('48.00'),
        'compare_at_price': None,
        'stock': 16,
        'image_path': 'images/products/ceramic-mug.svg',
        'badge': '',
        'is_featured': False,
    },
    {
        'category_slug': 'home-living',
        'name': 'Minimalist Ambient Bedside Clock',
        'slug': 'minimalist-ambient-bedside-clock',
        'sku': 'NM-HOM-411',
        'short_description': 'Auto-dimming OLED bedside clock with gentle chime alarm and USB-C passthrough.',
        'description': (
            'Reclaim your nightstand from phone screens. Ambient light sensors automatically dim '
            'the crisp amber display at dusk while a tactile top bar handles snooze and alarm.'
        ),
        'highlights': [
            'Auto-dimming warm amber LED matrix',
            'Ascending acoustic chime alarm',
            'Rear 15W USB-C charging port',
            'Backup coin battery preserves time during outages',
        ],
        'price': Decimal('64.00'),
        'compare_at_price': Decimal('79.00'),
        'stock': 11,
        'image_path': 'images/products/smart-clock.svg',
        'badge': 'Save 19%',
        'is_featured': True,
    },
]


class Command(BaseCommand):
    help = 'Seed initial categories, sample products, and a demo customer account.'

    def handle(self, *args, **options):
        cat_map = {}
        for cat_data in CATEGORIES:
            cat, _ = Category.objects.update_or_create(
                slug=cat_data['slug'],
                defaults={
                    'name': cat_data['name'],
                    'description': cat_data['description'],
                },
            )
            cat_map[cat.slug] = cat

        for item in PRODUCTS:
            category = cat_map[item['category_slug']]
            Product.objects.update_or_create(
                slug=item['slug'],
                defaults={
                    'category': category,
                    'name': item['name'],
                    'sku': item['sku'],
                    'short_description': item['short_description'],
                    'description': item['description'],
                    'highlights': item['highlights'],
                    'price': item['price'],
                    'compare_at_price': item['compare_at_price'],
                    'stock': item['stock'],
                    'image_path': item['image_path'],
                    'badge': item['badge'],
                    'is_featured': item['is_featured'],
                },
            )

        if not User.objects.filter(username='demo').exists():
            User.objects.create_user(
                username='demo',
                email='demo@novamart.local',
                password='DemoUser123!',
                first_name='Alex',
                last_name='Mercer',
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {Category.objects.count()} categories and {Product.objects.count()} products.'
            )
        )
