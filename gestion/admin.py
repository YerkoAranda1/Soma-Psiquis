from django.contrib import admin

from .models import (
    Institucion,
    Practicante,
    Disponibilidad,
    Solicitud
)


@admin.register(Institucion)
class InstitucionAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "activo")
    search_fields = ("nombre",)
    list_filter = ("activo",)


@admin.register(Practicante)
class PracticanteAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "nombre",
        "institucion",
        "activo"
    )

    search_fields = ("nombre",)
    list_filter = ("activo", "institucion")


@admin.register(Disponibilidad)
class DisponibilidadAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "practicante",
        "fecha",
        "hora_inicio",
        "hora_fin"
    )

    list_filter = ("fecha", "practicante")


@admin.register(Solicitud)
class SolicitudAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "codigo_estudiante",
        "semana",
        "estado",
        "disponibilidad",
        "fecha_registro"
    )

    search_fields = ("codigo_estudiante",)
    list_filter = ("estado", "semana")