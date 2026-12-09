from decimal import Decimal
import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from store.models import Category, Order, Product


class StorefrontTests(TestCase):
    def setUp(self):
        self.audio = Category.objects.create(name='Audio', slug='audio')
        self.workspace = Category.objects.create(name='Workspace', slug='workspace')

        self.headphones = Product.objects.create(
            category=self.audio,
            name='Studio Headphones',
            slug='studio-headphones',
            sku='SKU-1',
            short_description='Crisp wireless sound',
            description='Detailed studio description.',
            highlights=['ANC', '38h battery'],
            price=Decimal('100.00'),
            stock=5,
            is_featured=True,
        )
        self.lamp = Product.objects.create(
            category=self.workspace,
            name='Desk Lamp',
            slug='desk-lamp',
            sku='SKU-2',
            short_description='Warm LED desk light',
            description='Bright desk lamp.',
            price=Decimal('40.00'),
            stock=2,
        )
        self.user = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword123!',
            first_name='Alice',
            last_name='Smith',
        )

    def test_catalog_listing_search_and_category_filter(self):
        resp = self.client.get(reverse('store:home'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Studio Headphones')
        self.assertContains(resp, 'Desk Lamp')

        resp_cat = self.client.get(reverse('store:home'), {'category': 'audio'})
        self.assertContains(resp_cat, 'Studio Headphones')
        self.assertNotContains(resp_cat, 'Desk Lamp')

        resp_search = self.client.get(reverse('store:home'), {'q': 'Lamp'})
        self.assertContains(resp_search, 'Desk Lamp')
        self.assertNotContains(resp_search, 'Studio Headphones')

    def test_product_detail_view_and_404(self):
        resp = self.client.get(reverse('store:product_detail', kwargs={'slug': self.headphones.slug}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Studio Headphones')
        self.assertContains(resp, '38h battery')

        resp_404 = self.client.get(reverse('store:product_detail', kwargs={'slug': 'does-not-exist'}))
        self.assertEqual(resp_404.status_code, 404)

    def test_cart_api_add_update_remove_and_stock_clamping(self):
        # Add 10 headphones when stock is 5 -> clamps to 5
        resp = self.client.post(
            reverse('store:api_cart_add'),
            data=json.dumps({'product_id': self.headphones.id, 'quantity': 10}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['quantity'], 5)
        self.assertEqual(data['cart']['item_count'], 5)
        self.assertEqual(data['cart']['subtotal'], '500.00')
        self.assertEqual(data['cart']['shipping'], '0.00')

        # Update quantity to 2
        resp_upd = self.client.post(
            reverse('store:api_cart_update'),
            data=json.dumps({'product_id': self.headphones.id, 'quantity': 2}),
            content_type='application/json',
        )
        self.assertEqual(resp_upd.status_code, 200)
        self.assertEqual(resp_upd.json()['cart']['subtotal'], '200.00')

        # Remove item
        resp_rem = self.client.post(
            reverse('store:api_cart_remove'),
            data=json.dumps({'product_id': self.headphones.id}),
            content_type='application/json',
        )
        self.assertEqual(resp_rem.status_code, 200)
        self.assertEqual(resp_rem.json()['cart']['item_count'], 0)

    def test_guest_cart_preserved_on_login_and_order_checkout(self):
        # Guest adds item under $75 -> pays $6.95 shipping
        self.client.post(
            reverse('store:api_cart_add'),
            data=json.dumps({'product_id': self.lamp.id, 'quantity': 1}),
            content_type='application/json',
        )

        # Checkout redirects anonymous user to login
        resp_anon = self.client.get(reverse('store:checkout'))
        self.assertEqual(resp_anon.status_code, 302)
        self.assertIn('/login/', resp_anon.url)

        # Login preserves guest cart
        login_resp = self.client.post(
            reverse('store:login'),
            {'username': 'alice', 'password': 'StrongPassword123!', 'next': '/checkout/'},
        )
        self.assertRedirects(login_resp, reverse('store:checkout'))

        # Place order
        order_resp = self.client.post(
            reverse('store:checkout'),
            {
                'full_name': 'Alice Smith',
                'email': 'alice@example.com',
                'phone': '555-0199',
                'address': '42 Market Street',
                'city': 'Austin',
                'postal_code': '78701',
                'country': 'United States',
                'payment_method': Order.PAYMENT_CARD,
            },
        )
        self.assertEqual(order_resp.status_code, 302)

        order = Order.objects.get(user=self.user)
        self.assertEqual(order.subtotal_amount, Decimal('40.00'))
        self.assertEqual(order.shipping_amount, Decimal('6.95'))
        self.assertEqual(order.total_amount, Decimal('46.95'))
        self.assertEqual(order.items.count(), 1)

        # Stock decremented
        self.lamp.refresh_from_db()
        self.assertEqual(self.lamp.stock, 1)

        # Cart cleared
        cart_state = self.client.get(reverse('store:api_cart_state')).json()
        self.assertEqual(cart_state['cart']['item_count'], 0)

        # Other user cannot inspect Alice's order
        other = User.objects.create_user(username='bob', password='StrongPassword123!')
        self.client.force_login(other)
        forbidden_resp = self.client.get(reverse('store:order_detail', kwargs={'order_number': order.order_number}))
        self.assertEqual(forbidden_resp.status_code, 404)

    def test_registration_logs_user_in(self):
        resp = self.client.post(
            reverse('store:register'),
            {
                'username': 'charlie',
                'first_name': 'Charlie',
                'last_name': 'Brown',
                'email': 'charlie@example.com',
                'password1': 'ComplexPass987!',
                'password2': 'ComplexPass987!',
            },
        )
        self.assertRedirects(resp, reverse('store:home'))
        self.assertTrue(User.objects.filter(username='charlie').exists())
