from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .models import Checkout, Roupas, Usuario


class ListingSubmissionTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        settings = self.settings(MEDIA_ROOT=media.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.seller = Usuario.objects.create(pk=42, user=User.objects.create_user('seller', email='seller@example.test'))
        self.client.force_login(self.seller.user)

    def publish(self):
        # A one-pixel GIF, so validation exercises a real image upload.
        photo = bytes.fromhex('47494638396101000100800000000000ffffff21f90401000000002c'
                              '00000000010001000002024401003b')
        return self.client.post(reverse('criarAnuncio'), {
            'marca': 'Teste', 'tamanho': 'M', 'tipoRoupa': 'Casaco',
            'estado': 'Boa', 'descricao': 'Casaco azul', 'preco': '12',
            'img': SimpleUploadedFile('casaco.gif', photo, content_type='image/gif'),
        }, follow=True)

    def test_new_listing_appears_in_catalogue(self):
        self.assertContains(self.client.get(reverse('criarAnuncio')), 'name="tipoRoupa"')
        response = self.publish()
        item = Roupas.objects.get()
        self.assertEqual(item.idCliente, self.seller.pk)
        self.assertEqual(item.tipoRoupa, 'Casaco')
        self.assertTrue(item.foto.storage.exists(item.foto.name))
        self.assertRedirects(response, reverse('index'))
        self.assertContains(response, item.foto.url)
        self.assertContains(response, 'Teste')
        detail = reverse('especificacoesRoupa', args=[item.pk])
        self.assertContains(response, detail)
        self.assertContains(self.client.get(detail), 'Remover Anúncio')
        self.client.logout()
        detail_page = self.client.get(detail)
        self.assertContains(detail_page, 'seller@example.test')
        self.assertNotContains(detail_page, 'Remover Anúncio')
        self.assertContains(self.client.get(reverse('index')), item.foto.url)

    def test_same_photo_name_keeps_both_uploads(self):
        self.publish()
        cart = Checkout.objects.create(usuario=self.seller)
        cart.roupas.add(Roupas.objects.get())
        self.assertContains(self.publish(), 'Fazer checkout')
        first, second = Roupas.objects.order_by('pk')
        self.assertNotEqual(first.foto.name, second.foto.name)
        for item in (first, second):
            self.assertTrue(item.foto.storage.exists(item.foto.name))

    def test_invalid_submission_keeps_form_and_creates_no_listing(self):
        response = self.client.post(reverse('criarAnuncio'), {'marca': 'Teste'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors)
        self.assertFalse(Roupas.objects.exists())
