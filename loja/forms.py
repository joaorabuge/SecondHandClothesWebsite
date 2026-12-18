from django import forms

from .models import Roupas


class AnuncioForm(forms.ModelForm):
    img = forms.ImageField(label='Fotografia')

    class Meta:
        model = Roupas
        fields = ['marca', 'tamanho', 'tipoRoupa', 'preco', 'estado', 'descricao']
        labels = {'tipoRoupa': 'Tipo de roupa', 'preco': 'Preço (€)', 'descricao': 'Descrição'}
        widgets = {'estado': forms.TextInput(attrs={'list': 'condicoes'})}
