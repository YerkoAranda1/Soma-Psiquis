from django.urls import path
from . import views

app_name = "gestion"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    path("instituciones/", views.registros,
         {"tipo": "instituciones"}, name="instituciones"),

    path("practicantes/", views.registros,
         {"tipo": "practicantes"}, name="practicantes"),

    path("disponibilidad/", views.registros,
         {"tipo": "disponibilidad"}, name="disponibilidad"),

    path("solicitudes/", views.registros,
         {"tipo": "solicitudes"}, name="solicitudes"),

    path("solicitudes/<int:pk>/asignar/",
         views.asignar, name="asignar"),

    path("solicitudes/<int:pk>/cancelar/",
         views.cancelar, name="cancelar"),

    path("matematicas/", views.matematicas,
         name="matematicas"),
]