from django import forms

from .models import (
    Institucion,
    Practicante,
    Disponibilidad,
    Solicitud
)


class InstitucionForm(forms.ModelForm):

    class Meta:
        model = Institucion
        fields = ["nombre", "activo"]


class PracticanteForm(forms.ModelForm):

    class Meta:
        model = Practicante
        fields = ["institucion", "nombre", "activo"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["institucion"].queryset = (
            Institucion.objects.filter(activo=True)
        )


class DisponibilidadForm(forms.ModelForm):

    class Meta:
        model = Disponibilidad

        fields = [
            "practicante",
            "fecha",
            "hora_inicio",
            "hora_fin"
        ]

        widgets = {
            "fecha": forms.DateInput(
                attrs={"type": "date"}
            ),
            "hora_inicio": forms.TimeInput(
                attrs={"type": "time"}
            ),
            "hora_fin": forms.TimeInput(
                attrs={"type": "time"}
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["practicante"].queryset = (
            Practicante.objects.filter(
                activo=True,
                institucion__activo=True
            )
        )


class SolicitudForm(forms.ModelForm):

    class Meta:
        model = Solicitud
        fields = ["codigo_estudiante", "semana"]

        widgets = {
            "semana": forms.DateInput(
                attrs={"type": "date"}
            )
        }


class ProyeccionForm(forms.Form):

    demanda_inicial = forms.IntegerField(
        label="Solicitudes iniciales",
        min_value=0,
        max_value=100000,
        initial=20
    )

    tasa = forms.FloatField(
        label="Crecimiento semanal (%)",
        min_value=0,
        max_value=100,
        initial=10
    )

    semanas = forms.IntegerField(
        label="Semanas a proyectar",
        min_value=1,
        max_value=52,
        initial=8
    )

    practicantes = forms.IntegerField(
        min_value=0,
        max_value=1000,
        initial=3
    )

    cupos_por_practicante = forms.IntegerField(
        label="Cupos por practicante",
        min_value=0,
        max_value=100,
        initial=8
    )